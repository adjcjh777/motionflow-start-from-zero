# GVHMR：论文—代码对照梳理

> 审计日期：2026-08-26  
> 官方仓库：<https://github.com/zju3dv/GVHMR>  
> 本地路径：`D:\WSL_workspace\about_eassys\motionflow-start-from-zero\GVHMR`  
> 审计提交：`6ec3ca39336c50492c0fae65fba2fb831fc7d866`（`main`）  
> 论文：*World-Grounded Human Motion Recovery via Gravity-View Coordinates*，SIGGRAPH Asia 2024，arXiv `2409.06662v1`  
> 论文 HTML：<https://arxiv.org/html/2409.06662v1>  
> 项目页：<https://zju3dv.github.io/gvhmr/>

## 0. 结论先行

GVHMR 不是“先做逐帧 HMR，再把相机位姿乘上去”这么简单。它同时预测：

1. 相机坐标下的 SMPL-X 身体参数；
2. 每帧 Gravity-View（GV）坐标下的根朝向；
3. 人体自身坐标下的根位移速度；
4. 六个手脚关节的静止概率。

推理后，代码利用相邻帧相机相对旋转，只恢复 GV 坐标间绕重力轴的一维相对旋转，把所有帧统一到首帧 `GV_0`；再积分局部根速度，最后用静止关节和 CCD IK 修正轨迹及脚滑。

核心模型代码与 2024 年首发版本基本一致。当前 HEAD 相对首发提交 `cb702cd` 的主要变化是 2025 年加入 SimpleVO 并将 DPVO 改为可选、2026 年加入 SimpleVO 并行实现；因此，当前默认 demo 的相机旋转前端已经不是论文表格所用的 DPVO 协议。

本轮完成的是：

- 官方仓库及全部递归子模块拉取；
- 论文、项目页、README、配置、模型、训练、推理、后处理和评测源码对照；
- 170 个主仓库 Python 文件的 AST 语法检查；
- 数据字段、张量形状、151 维内部 ABI 和输出文件契约梳理。

本轮没有下载受许可约束的 SMPL/SMPL-X 模型、官方权重或数据集，也没有运行 GPU demo、训练或论文指标复现。因此，下文属于“论文与源码审计”，不是运行复现结果。

## 1. 一张图理解端到端链路

```text
输入单人视频
   │
   ├─ YOLOv8x：单人跟踪，得到 bbx_xyxy / bbx_xys
   ├─ ViTPose-H：17 个 COCO 2D 关键点 + 置信度
   ├─ HMR2.0a ViT：每帧 1024-D 图像特征
   └─ 相机旋转：静态单位阵 / SimpleVO（当前默认）/ DPVO（显式启用）
   │
   ▼
输入特征规范化与 early fusion
   ├─ 17×[x,y,conf] → 512-D
   ├─ bbox + K → 3-D CLIFF camera feature → 512-D
   ├─ 相对相机旋转 6D → 512-D
   └─ 图像特征 1024-D → 512-D
   │        四路逐元素相加
   ▼
12 层、8 头、512 hidden 的 RoPE Transformer
   │
   ├─ 151-D 归一化主输出
   ├─ 3-D weak-perspective camera
   └─ 6-D 静止关节 logits
   │
   ▼
EnDecoder
   ├─ 相机坐标 SMPL-X：pose / betas / root orientation / translation
   └─ GV 根朝向 + local root velocity
   │
   ▼
GV_0 全局恢复
   ├─ 相机相对旋转 → 相邻 GV 的纯 yaw 旋转
   ├─ 累乘到首帧 GV_0
   └─ 局部速度旋转到全局并积分
   │
   ▼
后处理
   ├─ 静止关节约束修正全局平移
   ├─ 接地
   └─ CCD IK 修正局部身体姿态
   │
   ▼
hmr4d_results.pt + incam/global 可视化视频
```

## 2. 论文模块与源码入口总表

| 论文概念 | 当前代码位置 | 对应程度 | 说明 |
|---|---|---:|---|
| 单目视频任务定义 | `hmr4d/model/gvhmr/gvhmr_pl_demo.py:16-45` | 直接对应 | 输出相机坐标和 `GV_0` 全局坐标两套 SMPL-X 参数 |
| GV 坐标定义 | `hmr4d/utils/geo/hmr_global.py:7-29` | 直接对应 | 训练时由相机旋转和重力方向构造 `R_c2gv` |
| GV 学习目标 | `hmr4d/model/gvhmr/utils/endecoder.py:102-137` | 直接对应 | `R_c2gv @ R_c` 编码为 6D rotation |
| 全局朝向恢复 | `hmr4d/model/gvhmr/pipeline/gvhmr_pipeline.py:321-384` | 直接对应 | 从预测的相机/GV 根朝向与相机相对旋转恢复 `GV_0` 轨迹 |
| 局部根速度积分 | `hmr4d/utils/geo/hmr_global.py:132-170` | 直接对应 | `v_global = R_root @ v_local`，再累积 |
| 四类视频特征 | `tools/demo/demo.py:99-200` | 直接对应 | bbox、2D keypoints、HMR2 图像特征、相机相对旋转 |
| Early fusion | `hmr4d/network/gvhmr/relative_transformer.py:54-140` | 直接对应 | 各分支映射到 512-D 后相加 |
| RoPE Transformer | `hmr4d/network/base_arch/transformer/encoder_rope.py` | 直接对应 | Q/K 应用 RoPE，12 层、8 头 |
| 长序列 attention mask | `hmr4d/network/gvhmr/relative_transformer.py:142-159` | 有实现差异 | 代码窗口总宽度为 120；论文公式按字面是相对位置 `±L` |
| 多任务输出 | `hmr4d/network/gvhmr/relative_transformer.py:161-184` | 直接对应 | 151-D、3-D camera、6-D static logits |
| CLIFF 弱透视到全透视平移 | `hmr4d/utils/geo/hmr_cam.py:103-150` | 直接对应 | 使用 bbox、焦距、主点恢复相机坐标平移 |
| 静止关节轨迹修正 | `hmr4d/model/gvhmr/utils/postprocess.py:19-118` | 直接对应 | 动态/静态相机各有一条实现 |
| CCD IK | `hmr4d/model/gvhmr/utils/postprocess.py:121-168`、`hmr4d/utils/ik/ccd_ik.py` | 直接对应 | 两次迭代，分别处理左右腿和左右手臂链 |
| 训练损失 | `hmr4d/model/gvhmr/pipeline/gvhmr_pipeline.py:110-318` | 部分细化/漂移 | 世界平移实际使用 L1；相机平移实际监督 weak-camera 参数 |
| 混合数据训练 | `hmr4d/configs/exp/gvhmr/mixed/mixed.yaml` | 直接对应 | AMASS、BEDLAM、H36M、3DPW |
| 论文指标 | `hmr4d/utils/eval/eval_utils.py` 和三个 metric callback | 直接对应 | 100 帧分块、首两帧对齐/全段对齐、RTE、Jitter、FS |

## 3. 仓库结构与建议阅读顺序

```text
GVHMR/
├─ tools/
│  ├─ demo/demo.py                 # 官方单视频端到端入口
│  ├─ demo/demo_folder.py          # 文件夹批量入口
│  └─ train.py                     # 训练/测试统一入口
├─ hmr4d/
│  ├─ configs/                     # Hydra 配置与任务覆盖
│  ├─ datamodule/                  # 训练集拼接、验证/测试 loader
│  ├─ dataset/                     # AMASS/BEDLAM/H36M/3DPW/RICH/EMDB
│  ├─ network/gvhmr/
│  │  └─ relative_transformer.py   # 主网络、early fusion、输出头
│  ├─ network/base_arch/
│  │  ├─ transformer/encoder_rope.py
│  │  └─ embeddings/rotary_embedding.py
│  ├─ model/gvhmr/
│  │  ├─ gvhmr_pl_demo.py          # demo 包装
│  │  ├─ gvhmr_pl.py               # Lightning 训练/评测包装
│  │  ├─ pipeline/gvhmr_pipeline.py
│  │  └─ utils/
│  │     ├─ endecoder.py           # 151-D 编解码、SMPL-X FK
│  │     └─ postprocess.py          # 接触修正和 IK
│  └─ utils/
│     ├─ geo/hmr_global.py          # GV 与全局运动几何
│     ├─ geo/hmr_cam.py             # bbox、K、weak camera
│     ├─ preproc/                   # YOLO、ViTPose、HMR2、VO
│     └─ eval/eval_utils.py         # 论文指标协议
└─ third-party/DPVO/                # 可选 DPVO 子模块
```

建议按以下顺序读：

1. `tools/demo/demo.py`
2. `hmr4d/model/gvhmr/gvhmr_pl_demo.py`
3. `hmr4d/model/gvhmr/pipeline/gvhmr_pipeline.py`
4. `hmr4d/network/gvhmr/relative_transformer.py`
5. `hmr4d/model/gvhmr/utils/endecoder.py`
6. `hmr4d/utils/geo/hmr_global.py`
7. `hmr4d/model/gvhmr/utils/postprocess.py`
8. `hmr4d/model/gvhmr/gvhmr_pl.py`
9. 各训练数据集和 `hmr4d/utils/eval/eval_utils.py`

## 4. 论文核心：Gravity-View 坐标

### 4.1 论文定义

在相机坐标中，令：

- 重力方向为 `g`；
- 相机视线为 `view = [0, 0, 1]^T`；
- GV 的 y 轴沿重力；
- GV 的 x 轴由重力与视线叉乘得到；
- GV 的 z 轴按右手系补齐。

公式可写为：

```text
y_GV = normalize(g)
x_GV = normalize(y_GV × view)
z_GV = x_GV × y_GV
R_c2gv = [x_GV, y_GV, z_GV]^T
Γ_GV = R_c2gv Γ_c
```

代码对应 `get_R_c2gv()`：

- `hmr4d/utils/geo/hmr_global.py:19`：把世界重力旋到相机坐标；
- `:20`：`y × view` 得到 GV x 轴；
- `:25`：`x × y` 得到 z 轴；
- `:27-28`：堆叠坐标轴并转置为 `R_c2gv`。

代码对退化情况也做了处理：若重力几乎与相机视线平行，叉乘模长接近零，则使用相机 x 轴 `[1,0,0]` 作为 GV x 轴。这是论文公式没有展开的数值保护。

### 4.2 为什么每帧都有自己的 GV

相机移动时，视线方向变化，所以每帧都有独立的 `GV_t`。网络预测的 `Γ_GV^t` 不能直接视为同一个全局坐标下的朝向。

代码在推理时不依赖真实重力或绝对相机外参，而是利用网络同时预测的：

- `global_orient_c`：相机坐标根朝向；
- `global_orient_gv`：GV 坐标根朝向。

由此反推出：

```text
R_c2gv^t = R_gv^t (R_c^t)^T
```

对应 `gvhmr_pipeline.py:343-349`。

再把相机视线变换到 GV 坐标，结合相邻相机旋转，将两帧视线投影到 GV 的 xz 平面，只计算绕重力轴的夹角。代码位于 `gvhmr_pipeline.py:351-367`。

最后把相邻 GV 旋转累乘到首帧：

```text
R_t_to_0[0] = I
R_t_to_0[t] = R_t_to_0[t-1] R_t_to_t-1[t]
R_root_world[t] = R_t_to_0[t] R_root_GV[t]
```

对应 `gvhmr_pipeline.py:369-376`。

这里的“world”实际是序列自己的首帧 `GV_0`，不是外部标定场景的绝对世界坐标。不同视频、不同相机或不同视角各自拥有独立的原点与水平 yaw；多个序列的 `smpl_params_global` 不能直接平均或拼接为同一世界。

### 4.3 根平移恢复

论文让网络预测人体局部坐标下的根位移：

```text
τ_w[0] = 0
τ_w[t] = Σ_{i=0}^{t-1} R_root_world[i] v_root[i]
```

代码对应：

- 编码训练目标：`hmr4d/utils/geo/hmr_global.py:132-148`；
- 推理解码积分：`hmr4d/utils/geo/hmr_global.py:151-170`；
- 总调用：`gvhmr_pipeline.py:378-381`。

最后代码用 `get_tgtcoord_rootparam(..., tsf="any->ay")` 做一次坐标约定转换，使导出的全局结果采用项目的 y-up 可视化坐标。不要只根据论文图示猜轴向，接入下游时应以导出数据和该函数为准。

## 5. Demo 推理调用链

### 5.1 命令行与配置

正式入口是：

```bash
python tools/demo/demo.py --video=docs/example_video/tennis.mp4 -s
```

调用链：

```text
tools/demo/demo.py
  └─ parse_args_to_cfg()
       ├─ register_store_gvhmr()
       └─ Hydra compose: hmr4d/configs/demo.yaml
            ├─ model/gvhmr/gvhmr_pl_demo
            ├─ network/gvhmr/relative_transformer
            └─ endecoder/gvhmr/v1_amass_local_bedlam_cam
```

关键选项：

| 选项 | 当前行为 |
|---|---|
| `-s` / `--static_cam` | 完全跳过 VO，使用逐帧单位相机旋转 |
| 无 `-s`、无 `--use_dpvo` | 使用 SimpleVO；这是当前默认移动相机路径 |
| `--use_dpvo` | 使用 DPVO 子模块和 `dpvo.pth` |
| `--f_mm N` | 使用全画幅等效焦距；参数类型当前是整数 |
| `--verbose` | 额外输出 bbox 和 2D skeleton overlay |

README 第 36 行仍写着“否则由 DPVO 估计”，但当前 `demo.py:149-168` 明确是 SimpleVO 默认、DPVO 显式启用。复现论文 DPVO 表格时必须使用 `--use_dpvo`，不能把当前默认 SimpleVO 结果当成论文协议结果。

### 5.2 预处理

`run_preprocess()` 位于 `tools/demo/demo.py:99-172`。

#### YOLO 单人跟踪

`Tracker.get_one_track()`：

- YOLOv8x、`conf=0.5`、只检测 person 类、GPU；
- 对每个 track 汇总 bbox 面积；
- 选择累计面积最大的一个 track；
- 缺失帧线性插值；
- 两次 5 帧移动平均平滑。

因此官方 demo 是单人管线，不是多人物恢复。多人视频中选中的也不是语义指定人物，而是累计 bbox 面积最大的轨迹。

#### ViTPose

`VitPoseExtractor.extract()`：

- ViTPose-Huge COCO 256×192；
- 实际 crop 输入来自统一的 256×256 HMR crop，再取横向 `32:224`；
- batch size 16；
- 默认水平翻转测试；
- 输出 `[F,17,3] = [x_pixel,y_pixel,confidence]`。

#### HMR2 图像特征

`Extractor.extract_video_features()`：

- HMR2.0a ViT；
- 目标 crop 256×256；
- batch size 16；
- 输出 `[F,1024]`，只使用图像编码特征，不直接采用 HMR2 的身体参数作为 GVHMR 输出。

#### 相机旋转

三条路径最终都只给 GVHMR 提供相机相对旋转：

1. 静态相机：`R_w2c[t] = I`；
2. SimpleVO：SIFT + pycolmap 两视图求解，默认每 8 帧取样，再插值到全帧；
3. DPVO：输出平移和四元数，但 `load_data_dict()` 只取四元数构造旋转。

随后：

```text
R_t_to_t+1 = R_w2c[t+1] (R_w2c[t])^T
cam_angvel = rotation_6d(R_t_to_t+1)
```

对应 `hmr4d/utils/geo_transform.py:567-576`。

### 5.3 模型输入契约

`load_data_dict()` 生成：

| 字段 | 形状 | 语义 |
|---|---:|---|
| `length` | scalar | 帧数 |
| `bbx_xys` | `[F,3]` | bbox 中心 x/y 和正方形边长，像素 |
| `kp2d` | `[F,17,3]` | COCO17 像素坐标和置信度 |
| `K_fullimg` | `[F,3,3]` | 全图内参 |
| `cam_angvel` | `[F,6]` | 相邻相机旋转的 6D 表示，末帧复制前一项 |
| `f_imgseq` | `[F,1024]` | HMR2 ViT 特征 |

`DemoPL.predict()` 加 batch 维，并用 bbox 将 2D 关键点归一化到 `[-1,1]`。

### 5.4 Early fusion 与 Transformer

`NetworkEncoderRoPE.forward()` 的实际输入处理：

1. 2D 关键点置信度 `>0.5` 才可见；
2. 可见关节的 x/y 各映射到 32-D；
3. 不可见关节使用每个关节独立学习的 32-D token；
4. 17×32 展平后，经 MLP 映射到 512-D；
5. CLIFF bbox 特征、相机旋转特征、HMR2 特征分别映射到 512-D；
6. 四个 512-D 向量逐元素相加。

Transformer 配置：

| 参数 | 值 |
|---|---:|
| hidden dim | 512 |
| encoder layers | 12 |
| attention heads | 8 |
| head dim | 64 |
| MLP ratio | 4 |
| dropout | 0.1 |
| training max length | 120 |
| RoPE cache length | 4096，超过后动态生成 |

RoPE 只施加在 Q/K，不施加在 V。每个 block 的 attention 和 MLP 残差还有可学习 gate，并在初始化时置零。

长序列注意力实现有一个值得记录的论文—代码差异：

- 论文公式写 `-L < t-s < L`，若 `L=120` 按字面理解可覆盖接近 239 个位置；
- 当前代码对长度大于 120 的序列构造“总宽度恰好 120”的窗口，内部使用 `max_len // 2` 向两侧展开，并在序列边缘平移窗口。

所以实际 receptive field 应以源码的 120 帧总窗口为准。

## 6. 151 维主输出 ABI

`final_layer` 输出的 `pred_x` 是经过统计量归一化的 151-D 向量。只有经过 `EnDecoder.decode()` 后才是物理语义参数。

| 切片 | 维数 | 解码后语义 | 表示 |
|---|---:|---|---|
| `0:126` | 126 | 21 个局部 body joint pose | 21×6D rotation → axis-angle `[F,63]` |
| `126:136` | 10 | SMPL-X betas | `[F,10]` |
| `136:142` | 6 | 相机坐标根朝向 | 6D rotation → axis-angle `[F,3]` |
| `142:148` | 6 | GV 坐标根朝向 | 6D rotation → axis-angle `[F,3]` |
| `148:151` | 3 | 根的局部帧间位移 | 米/帧意义下的训练目标 |

另有两个独立输出头：

| 输出 | 形状 | 说明 |
|---|---:|---|
| `pred_cam` | `[B,F,3]` | weak-perspective `[s,tx,ty]`，反归一化后 `s>=0.25` |
| `static_conf_logits` | `[B,F,6]` | 左踝、左脚、右踝、右脚、左腕、右腕的静止 logits |

网络会对有效帧的 10-D betas 求时间均值，再复制到所有帧，因此最终 shape 在整段视频内恒定。

不要直接把 `net_outputs.model_output.pred_x` 作为 SMPL 参数使用；它仍在 `MM_V1_AMASS_LOCAL_BEDLAM_CAM` 的标准化空间。下游应优先读取已经解码的 `smpl_params_global`、`smpl_params_incam`，或至少读取 `net_outputs.decode_dict`。

## 7. 相机坐标输出

解码后的相机坐标结果由：

```python
{
    "body_pose":     [B,F,63],
    "betas":         [B,F,10],
    "global_orient": [B,F,3],
    "transl":        [B,F,3],
}
```

组成。

其中 `transl` 不是 151-D 主头的一部分，而是独立 `pred_cam` 结合 bbox 和内参恢复：

```text
sb = s × bbox_size
cx = 2 × (bbox_center_x - principal_x) / sb
cy = 2 × (bbox_center_y - principal_y) / sb
tz = 2 × focal / sb
translation = [tx + cx, ty + cy, tz]
```

对应 `hmr4d/utils/geo/hmr_cam.py:124-136`。

因此相机坐标平移和尺度高度依赖：

- bbox 跟踪稳定性；
- 主点假设；
- 焦距是否合理；
- 人体是否被截断；
- 单人 track 是否选择正确。

没有提供 `--f_mm` 时，代码使用图像对角线长度作为像素焦距，对应固定约 53° 对角 FOV。这只是先验估计，不是相机标定。

## 8. 全局后处理与 IK

### 8.1 动态相机路径

`pp_static_joint()`：

1. 对全局 SMPL-X 做 FK；
2. 取六个手脚关节相邻帧位移；
3. 只保留 logit `>0` 的静止候选；
4. 对候选 logits 做 softmax，得到关节位移加权平均；
5. 从人体根位移中减去这部分“静止关节不该发生的位移”；
6. 重新累积全局平移；
7. 对 x/z 平移做高斯平滑；
8. 用全序列最低 y 把人物放到地面。

### 8.2 静态相机路径

`pp_static_joint_cam()` 额外使用相机静止先验：

- 平滑相机坐标根平移；
- 从首帧求一个固定 `T_c2w`；
- 若全局根与由相机坐标变换来的根偏差超过 0.25 m，逐帧做最多 0.02 m 的渐进修正；
- 静止概率阈值使用 `sigmoid(logit)>0.8`；
- 静止关节只修正水平 x/z，不修正 y。

### 8.3 CCD IK

`process_ik()` 先根据静止概率在时间上滚动关节目标位置，再分别对四条链执行 CCD：

- 左腿：root → left hip → knee → ankle → foot；
- 右腿：root → right hip → knee → ankle → foot；
- 左手臂：spine/neck → shoulder → elbow → wrist；
- 右手臂：spine/neck → shoulder → elbow → wrist。

每条链 `max_iter=2`。IK 修改的是 21 个局部 body pose；修正后的 body pose 同时写回 global 和 incam 输出。

## 9. 训练链路

### 9.1 正式命令

```bash
python tools/train.py exp=gvhmr/mixed/mixed
```

调用链：

```text
tools/train.py
  ├─ register_store_gvhmr()
  ├─ Hydra compose train.yaml + exp/gvhmr/mixed/mixed.yaml
  ├─ DataModule
  │    └─ ConcatDataset(AMASS, BEDLAM, H36M, 3DPW)
  ├─ GvhmrPL
  │    └─ Pipeline
  │         ├─ NetworkEncoderRoPE
  │         └─ EnDecoder
  └─ Lightning Trainer.fit()
```

### 9.2 当前配置

| 项目 | 当前源码值 |
|---|---:|
| 设备 | 2 GPU |
| 每 GPU batch | 128 |
| global batch | 256 |
| precision | 16-mixed |
| max epochs | 500 |
| optimizer | AdamW |
| learning rate | `2e-4` |
| LR schedule | epoch 200、350 乘 0.5 |
| gradient clip | 0.5 |
| train sequence | 最大 120 帧 |
| validation interval | 每 10 epoch |

论文 arXiv v1 写“500 epochs 后收敛”；当前训练配置的 `max_epochs` 也是 500。但 README 和项目页说明发布 checkpoint 是 2×4090、420 epochs。最合理的解释是：训练 recipe 上限为 500，而公开 checkpoint 在 420 epoch 保存/选定。复现时必须在报告中区分“配置上限 500”和“发布权重 420”，不要混写成一个事实。

### 9.3 四个训练数据源

| 数据源 | 世界监督 | 图像特征 | bbox | 真实 ViTPose | 代码作用 |
|---|---:|---:|---:|---:|---|
| AMASS | 是，模拟相机 | 全零 | 训练时由投影生成 | 否 | 大规模纯动作、速度和相机轨迹增强 |
| BEDLAM | 是 | 是 | 是 | 否 | 合成图像与完整全局监督 |
| H36M | 是 | 是 | 是 | 否 | 室内真实视频与标定相机 |
| 3DPW train | 否，仅 incam | 是 | 是 | 否 | in-camera 身体监督，屏蔽 151-D 的全局部分 |

当前四个训练数据类都把 `mask["vitpose"]` 设为 false。训练时的 2D observation 主要来自 GT 3D 关节投影后加入 WHAM 风格噪声、遮挡、手脚扰动，而不是直接使用预存真实 ViTPose。

AMASS 还包含：

- 动作速度插值增强；
- betas 高斯扰动；
- 绕重力轴的随机全局 yaw；
- 静态/动态模拟相机轨迹；
- 固定 120 帧输出。

### 9.4 损失：论文表述与实际代码

基础损失是归一化 151-D 目标的 MSE。3DPW 样本只监督 `0:142`，屏蔽 GV 根朝向和局部根速度 `142:151`。

额外损失如下：

| 代码名 | 权重 | 实际实现 | 说明 |
|---|---:|---|---|
| `cr_j3d_loss` | 500 | MSE | 相机坐标、root-relative 22 joints |
| `transl_c_loss` | 1 | MSE | 实际监督反算的 weak-camera `[s,tx,ty]`，不是直接监督 `transl_c` |
| `cr_vert_loss` | 500 | MSE | 相机坐标、root-relative 437 verts |
| `j2d_loss` | 1000 | MSE | 3D joints 投影到 bbox `[0,1]` |
| `verts2d_loss` | 1000 | MSE | 437 verts 投影到 bbox `[0,1]` |
| `transl_w_loss` | 1 | L1 | 用 GT 全局朝向旋转预测局部速度后积分 |
| `static_conf_loss` | 1 | BCEWithLogits | 静止标签阈值 0.15 m/s |

论文正文把额外平移项概括为 L2；当前源码的世界平移项明确使用 `F.l1_loss`。这是复现实现时应以源码为准的细节。

另一个重要训练/推理差异：训练 `transl_w_loss` 使用 GT `global_orient_w` 来积分预测速度，避免把朝向误差混入该项；推理才使用预测恢复的全局朝向。

## 10. 评测协议与论文数字如何落到代码

正式复现命令：

```bash
python tools/train.py \
  global/task=gvhmr/test_3dpw_emdb_rich \
  exp=gvhmr/mixed/mixed \
  ckpt_path=inputs/checkpoints/gvhmr/gvhmr_siga24_release.ckpt
```

`GvhmrPL.validation_step()` 在 test 阶段开启后处理，并对配置中带 `fliptest` 的数据执行水平翻转推理后平均 incam body pose、root orientation 和 betas。

### 10.1 Camera-space

`compute_camcoord_metrics()`：

- 先按 pelvis 对齐；
- PA-MPJPE：逐帧 similarity Procrustes；
- MPJPE：pelvis 对齐后直接算；
- PVE：pelvis 对齐后的顶点误差；
- Accel：二阶差分误差并乘 `fps²`。

### 10.2 World-grounded

`compute_global_metrics()`：

- 按 100 帧切块；
- 内部 `waa_mpjpe`：整块所有关节做 similarity alignment，对应论文 `WA-MPJPE_100`；
- 内部 `wa2_mpjpe`：只用块内前两帧估计 similarity transform，再作用于整块，对应论文 `W-MPJPE_100`；
- RTE：全序列 root trajectory 做固定尺度刚体对齐后，除以 GT 总路程；
- Jitter：三阶有限差分，按 30 fps 缩放，代码最后除以 10；
- Foot Sliding：用 GT SMPL 足部四个顶点的帧间位移 `<1 cm/frame` 定义接触，再测预测足点位移。

论文中有代表性的 DPVO 协议结果：

| 数据集 | WA-MPJPE_100 | W-MPJPE_100 | RTE | Jitter | Foot Sliding |
|---|---:|---:|---:|---:|---:|
| RICH | 78.8 mm | 126.3 mm | 2.4% | 12.8 | 3.0 mm |
| EMDB-2 | 111.0 mm | 276.5 mm | 2.0% | 16.7 | 3.5 mm |

这些是论文作者报告值，不是本轮本机复现值。

论文的 1430 帧运行时间也应拆开理解：YOLO、ViTPose、ViT feature、DPVO 合计 46.0 秒，GVHMR core 约 0.28 秒；0.28 秒不是端到端耗时。

## 11. Demo 输出与落盘 ABI

默认目录：

```text
outputs/demo/<video_name>/
├─ 0_input_video.mp4
├─ preprocess/
│  ├─ bbx.pt
│  ├─ vitpose.pt
│  ├─ vit_features.pt
│  └─ slam_results.pt
├─ hmr4d_results.pt
├─ 1_incam.mp4
├─ 2_global.mp4
└─ <video_name>_3_incam_global_horiz.mp4
```

预处理缓存：

| 文件 | 主要内容 |
|---|---|
| `bbx.pt` | `bbx_xyxy [F,4]`、`bbx_xys [F,3]` |
| `vitpose.pt` | `[F,17,3]` |
| `vit_features.pt` | `[F,1024]` |
| `slam_results.pt` | SimpleVO 为 NumPy `[F,4,4]`；DPVO 为 NumPy `[F,7]` |

`hmr4d_results.pt` 顶层结构：

```python
{
  "smpl_params_global": {
    "body_pose": [F,63],
    "betas": [F,10],
    "global_orient": [F,3],
    "transl": [F,3],
  },
  "smpl_params_incam": {
    "body_pose": [F,63],
    "betas": [F,10],
    "global_orient": [F,3],
    "transl": [F,3],
  },
  "K_fullimg": [F,3,3],
  "net_outputs": {
    "model_output": {
      "pred_context": [1,F,512],
      "pred_x": [1,F,151],
      "pred_cam": [1,F,3],
      "static_conf_logits": [1,F,6],
    },
    "decode_dict": {...},
    ...
  }
}
```

该文件通过 `torch.save` 写入，本质上是 pickle 体系。不要加载不可信来源的 `.pt` 文件。

## 12. 与 MotionFlow/下游动作管线对接时的关键约束

1. 优先读取 `smpl_params_global`，不要直接使用归一化的 `pred_x`。
2. `global` 是以该视频首帧 `GV_0` 为基准的序列局部世界，不是外部 rig/world 的绝对坐标。
3. 当前输出只预测 root + 21 个 body joints 和 10 betas；不预测手指、表情、眼睛和下颌姿态。
4. `body_pose` 与 `global_orient` 是 axis-angle，不是四元数，也不是 6D rotation。
5. `transl` 单位按 SMPL 米制理解；但速度和接触逻辑硬编码 30 fps。
6. 下游若需要统一帧率，必须在进入 GVHMR 前或输出后明确重采样；不能仅修改视频容器 fps。
7. 下游若需要多视角共享世界，应使用真实时间戳、内参、畸变和外参，把每路 incam/2D 观测重新拟合到共同世界；不能平均各路 `smpl_params_global`。
8. 机器人重定向还必须另做 SMPL-X→机器人关节映射、关节限位、接触和动力学检查；GVHMR 输出本身不构成机器人可执行轨迹证明。

## 13. 当前代码中最重要的坑与漂移

### 13.1 固定 30 fps，但不做真正重采样

`parse_args_to_cfg()` 逐帧复制输入视频，并以 `fps=30` 写出；它保留所有帧，没有按输入 fps 进行抽帧或插值。模型、静止速度阈值、运行时间显示、渲染也都按 30 fps。

因此：

- 60 fps 输入会被当成 30 fps，时长翻倍、动作速度减半；
- 25 fps 输入会被当成 30 fps，动作加速；
- 根局部速度和静止标签的物理时间尺度会偏离训练分布。

正式使用前应先把输入真正转码/重采样为恒定 30 fps，并核对实际帧数与时间戳。

### 13.2 当前默认 VO 不是论文 DPVO

SimpleVO 是 2025 年之后加入的代码路径。论文定量表中的相机来源是 DPVO 或 GT gyro。SimpleVO demo 可用于当前快速推理，但不能直接声称复现论文 DPVO 指标。

### 13.3 单人、单轨迹

官方 demo 只选累计 bbox 面积最大的一个 YOLO track；没有身份指定、多人关联输出或遮挡后的可靠重识别接口。

### 13.4 长序列不是全局注意力

长度超过 120 后，每个 token 只看一个总宽度 120 的局部窗口；模型仍然是并行推理，但不是无限长度全局 attention。

### 13.5 形状和手部能力边界

输出名称是 SMPL-X，但学习目标只有 21 个 body joints。手指、面部和眼睛参数由 body model 默认值补齐；不能把它描述为全身手部动作捕捉。

### 13.6 两个陈旧/不可用入口

不要使用 `hmr4d/build_gvhmr.py`：

- 它加载 `hmr4d/configs/demo_gvhmr_model/siga24_release.yaml`；
- 该路径在当前仓库不存在；
- 全仓库也没有其他调用者。

`hmr4d/configs/siga24_release.yaml` 也不是当前 demo 的配置入口：

- 它指向不存在的 `NetworkEncoderRoPEV2`；
- 还传入当前 `NetworkEncoderRoPE` 不接受的若干旧参数。

正式路径是 `tools/demo/demo.py` + `hmr4d/configs/demo.yaml` + Hydra 动态注册配置。

### 13.7 依赖清单缺少 `yacs`

`hmr4d/network/hmr2/hmr2.py` 和 HMR2 config 直接导入 `yacs`，但当前 `requirements.txt` 没有声明它。环境安装后若出现 `ModuleNotFoundError: yacs`，需显式安装：

```bash
pip install yacs
```

### 13.8 原生 Windows 不是官方环境

官方依赖固定 Python 3.10、PyTorch 2.3.0+CUDA 12.1，并引用 Linux x86_64 的 PyTorch3D wheel；训练 datamodule 还直接导入 Unix `resource` 模块。推荐在 WSL2/Linux 中运行，不要把当前 Windows Python 3.13 当作可运行环境。

### 13.9 权重、数据与许可证不是一个开放边界

- 代码许可证仅允许教育、研究和非营利使用；修改后的分发还要求开源；商业使用需联系作者。
- SMPL/SMPL-X 模型需要分别注册并接受其许可证。
- 官方预处理训练/评测数据仍受 AMASS、BEDLAM、H36M、3DPW、EMDB、RICH 原始许可约束。
- 仓库没有 release tag；交接和实验必须记录完整 commit hash。

## 14. 安装与运行路线（尚未执行）

建议在 WSL/Linux 的 ext4 工作目录中另建运行副本或 worktree，再按官方 Python 3.10 环境安装。当前源码审计副本保持干净。

基础环境：

```bash
conda create -y -n gvhmr python=3.10
conda activate gvhmr
pip install -r requirements.txt
pip install yacs
pip install -e .
```

权重和 body model 按 `docs/INSTALL.md` 放入：

```text
inputs/checkpoints/
├─ body_models/smplx/SMPLX_NEUTRAL.npz
├─ body_models/smpl/SMPL_NEUTRAL.pkl
├─ gvhmr/gvhmr_siga24_release.ckpt
├─ hmr2/epoch=10-step=25000.ckpt
├─ vitpose/vitpose-h-multi-coco.pth
├─ yolo/yolov8x.pt
└─ dpvo/dpvo.pth                 # 仅 DPVO 路径需要
```

三类 smoke 应分开：

```bash
# 1. 静态相机，不需要 VO
python tools/demo/demo.py --video=docs/example_video/tennis.mp4 -s

# 2. 移动相机，当前默认 SimpleVO
python tools/demo/demo.py --video=/path/to/video_30fps.mp4

# 3. 论文相机前端协议之一：DPVO
python tools/demo/demo.py --video=/path/to/video_30fps.mp4 --use_dpvo
```

验证顺序建议：

1. 检查输入确实为恒定 30 fps；
2. 检查 YOLO 是否选中目标人物；
3. 检查 `vitpose_video_overlay.mp4`；
4. 检查 `slam_results.pt` 旋转是否平滑；
5. 检查 incam mesh 与图像对齐；
6. 检查 global 朝向、地面、速度和脚滑；
7. 最后才进入 MotionFlow/GMR/机器人重定向。

## 15. 本轮验证记录与证据边界

### 已验证

- 主仓库 `main` 与 `origin/main` 对齐；
- HEAD：`6ec3ca39336c50492c0fae65fba2fb831fc7d866`；
- DPVO 及其 DBoW2、Pangolin、pybind11、vcpkg 子模块已递归拉取到固定提交；
- Git 工作树干净；
- 主仓库 217 个 tracked files，其中 171 个 tracked Python files；
- `hmr4d/` 和 `tools/` 共 170 个 Python 文件通过 AST 解析；
- 发现两个 docstring 的无效转义 `SyntaxWarning`，不影响 AST 通过；
- 论文公式、主表、运行时间、训练数据与当前源码路径完成对照；
- 确认 `build_gvhmr.py` 的配置路径不存在；
- 确认旧 `siga24_release.yaml` 目标类不存在；
- 确认 `yacs` 被源码导入但未列入 requirements。

### 尚未验证

- 官方 checkpoint 哈希与可加载性；
- SMPL/SMPL-X 资产完整性；
- CUDA/PyTorch3D/DPVO 编译与 ABI；
- tennis demo 的实际输出；
- SimpleVO、DPVO 与静态相机三条端到端路径；
- 3DPW/RICH/EMDB 论文指标复现；
- 训练收敛、420/500 epoch checkpoint 对应关系；
- 真实多视角、真实异步视频或机器人端效果。

## 16. 官方来源

- 论文：<https://arxiv.org/abs/2409.06662>
- 论文 HTML：<https://arxiv.org/html/2409.06662v1>
- 项目页：<https://zju3dv.github.io/gvhmr/>
- 当前审计提交：<https://github.com/zju3dv/GVHMR/tree/6ec3ca39336c50492c0fae65fba2fb831fc7d866>
- 安装说明：<https://github.com/zju3dv/GVHMR/blob/6ec3ca39336c50492c0fae65fba2fb831fc7d866/docs/INSTALL.md>


# YOTO 本地视觉证据包

> 任务：对本地渲染的 22 页图像逐页视觉阅读，提取可供后续 Obsidian 深读笔记引用的论文证据。
>
> 约束：未联网；未读取外部网页/代码；未编辑任何 Obsidian 或 YOTO 笔记。本包只记录视觉可见内容与明确的阅读不确定性。

## 0. 证据范围与读取方法

- 图像来源：tmp/pdfs/yoto_render/page-01.png 至 page-22.png。
- 实际查看：22/22 页，逐页以原始细节视觉检查。
- 论文标题：*You Only Teach Once: Learn One-Shot Bimanual Robotic Manipulation from Video Demonstrations*。
- 首页可见 venue/date：Robotics: Science and Systems 2025，Los Angeles，2025-06-21 至 2025-06-25。
- 页面 1--11 为主文，12--16 为参考文献续页，17--22 为 appendix / additional results。
- 本 PDF 是图像型渲染；如下若精确下标、公式括号、表格 tick 或小字号数值无法可靠辨认，明确标为 unreadable at render，不根据常识补全。

### 0.1 作者事实、视觉推导与建议必须分层

| 标记 | 含义 |
|---|---|
| 作者事实 | 图像中可见的论文文字、图、公式、表格或图注 |
| 视觉读取不确定 | 页面存在但当前 render 无法安全辨认的精确符号/数值 |
| 审计推导 | 根据作者事实得出的接口/证据边界解释 |
| MotionFlow 建议 | 为后续工作提出的数据合同/拒绝门，不是 YOTO 已实现或验证的结论 |

## 1. 每页/章节索引

| 渲染页 | 可见章节/证据位置 | 可提取内容 | 读取状态 |
|---:|---|---|---|
| 01 | 首页、Fig.1、Abstract、Intro开头 | 标题、双 Aubo i5/双目视觉/平行夹爪示意；异步与同步任务类别；YOTO总目标 | 可读 |
| 02 | Intro结尾、Related Work | four contributions；one-shot teaching / data proliferation / BiDP定位 | 可读 |
| 03 | Fig.2、III Hardware System | 端到端框架；双臂放置、夹爪、第三人称双目相机 | 可读 |
| 04 | IV Method A/B、Algorithm 1 | problem I-O、ML objective、手部轨迹抽取、MANO/3D hand pose算法 | 算法精确索引部分有小字不确定 |
| 05 | Fig.3、injection / motion mask / verification / Sec IV-C | keyframes、camera-to-robot hand-eye、真实机器人验证、motion mask、auto-rollout Eq.(2) | Eq.(2)少量上下标需复核 |
| 06 | Table I、geometric transformation、BiDP、Eq.(3) | 采集扩增时间、object point cloud、diffusion representation | Eq.(3)括号内noise位置需复核 |
| 07 | Fig.4、Table II、tasks | 五任务、同步/异步、物体/子步骤/keyframes/类别/示范数量 | 可读 |
| 08 | Fig.5、Table III、training/eval | ×100扩增、基线、ablation、500/1000 epochs、OOD设置 | Table III tick组合部分不完全清晰 |
| 09 | Tables IV--VI、result analysis开头 | in-distribution / OOD详细表、平均成功率 | Table IV/VI 的所有细胞小字部分 unreadable at render |
| 10 | Fig.7、result analysis | 五个真实机器人任务可视化、对基线的作者总结 | 可读 |
| 11 | Fig.8、Conclusion/Limitation | 两个新任务、失败/限制、接触丰富异步与非抓取同步示例 | 可读 |
| 12 | References 1--22 | 引用页 | 不作为方法证据 |
| 13 | References 23--45 | 引用页 | 不作为方法证据 |
| 14 | References 46--68 | 引用页 | 不作为方法证据 |
| 15 | References 69--91 | 引用页 | 不作为方法证据 |
| 16 | References 92--108 | 引用页 | 不作为方法证据 |
| 17 | Appendix A、Fig.9 | BiDP implementation：13-D proprio、7-D action、SIM(3) encoder、训练设置、VFM object masks | 可读 |
| 18 | Appendix B、Fig.10--11 | 物体尺寸表、任务详情、手轨迹可视化 | 图中部分厘米数小字只做引用，不全面转录 |
| 19 | Appendix B、Fig.12 | 工作台可达区域、object placement/proxy points、keyframe抽取说明 | 可读 |
| 20 | Figs.13--14 | 真实机器人 rollout montage、两项新任务 | 定性证据 |
| 21 | Appendix C 开头、Fig.15 | 评估视频、两个新任务、失败案例说明开始 | 可读 |
| 22 | Appendix C 续页 | 失败案例逐项文字续述 | 可读 |

## 2. 一句话结论与严格边界

YOTO 的作者提出：从一次第三人称双目人手视频中抽取左右手的 3D 轨迹和开闭状态，简化为关键帧，注入两台固定双臂机器人；再以真实机器人 auto-rollout 验证、物体点云几何变换扩增示范，训练定制的双臂 diffusion policy（BiDP）。

这不等于：

- 人手 3D 轨迹已被 metrically calibrated 到任何机器人坐标；
- 双目观察已被证明为时间同步多相机或可用于多视图人体动作捕捉；
- 视觉抽取、action injection、diffusion policy、真实 rollout 的每一环都无误；
- 论文中的真实机器人成功率证明 MotionFlow、其他机器人、ONNX、仿真或硬件安全。

## 3. 问题定义、输入与输出

### 3.1 可见问题公式

第 04 页定义双臂 manipulation：机器人从双目视觉观测 $O$ 和机器人 proprioceptive state $S$ 预测 actions $A$。页面可见 action space 由每臂的三维位置、三维旋转和 gripper open/closed state 组成；形式上约为 position in $\mathbb R^3$、rotation in $SO(3)$、gripper binary state。

可见 imitation objective 近似为：

$$
\ell
=
\mathbb E_{(O,A^i)\sim\mathcal D}
\left[
\sum_{t=0}^{T-1}
\log\pi_\theta
\left(
A_t^i\mid O_t,S_t^i
\right)
\right].
\tag{Y1}
$$

### 3.2 公式 Y1 的证据解释

| 项 | 可见语义 | 维度/角色 | 证据边界 |
|---|---|---|---|
| $\mathcal D$ | labeled demonstrations | observation-action trajectories | 不是后续扩增后的全部真实人类数据 |
| $O_t$ | binocular visual observation | 左/右相机相关观测 | 非全局场景/无外部标定说明 |
| $S_t^i$ | robot proprio state | 第 $i$ 个机械臂状态 | appendix给每臂13-D细节 |
| $A_t^i$ | action | position/rotation/gripper | 不代表 torque、force或joint-level action |
| $\pi_\theta$ | policy | observation-conditioned action distribution | 作者文字称 maximum-likelihood style objective；符号正负号未在视觉图中单独解释 |

视觉读取不确定：第 04 页公式的 exact superscript/动作符号较小；Y1 保留可见的条件 likelihood 结构，不主张其为完整训练 loss（后文实际 BiDP 使用 diffusion objective）。

### 3.3 论文 I-O 合同

| 输入级别 | 作者可见描述 | 输出级别 | 作者可见描述 |
|---|---|---|---|
| 人类示范 | single third-person binocular observation | 人手运动 | 左/右手 3D pose、point trajectory、open/closed |
| 机器人设置 | two fixed-base Aubo i5、parallel-jaw grippers | robot keyframe actions | 6-DoF pose / gripper state，camera-to-robot transform 后注入 |
| 任务对象 | segmentation + stereo point cloud | policy observation | task-relevant manipulated object point clouds + robot state |
| one-shot teaching | verified refined keyframes | training trajectories | auto-rollout verification + geometric transformation expansion |
| diffusion policy | point cloud、state、timestamp、noisy action | predicted action | customized bimanual action organization |

## 4. 双臂硬件、夹爪与相机 setup

### 4.1 视觉可见硬件事实

| 组件 | 可见证据位置 | 作者事实 |
|---|---|---|
| 两臂 | p.01 Fig.1 / p.03 Sec.III | 两台 Aubo i5 固定基座双臂，相对放置 |
| 可达范围 | p.03 Sec.III | 每臂 span 约 880 mm；Fig.1 标注约 110 cm 工作区间 |
| 末端 | p.01 / p.03 | 两个 parallel-jaw grippers；p.03文字称最大 opening 80 mm |
| 相机 | p.01 Fig.1 / p.03 | single third-person binocular stereo camera，DexSense 3D industrial camera；读取 raw left/right images 做后处理 |
| 标定 | p.05 | 将 keypose 从 camera coordinate 转到 robot coordinate，使用 pre-measured hand-eye calibration transform |

### 4.2 setup 的不可证明项

- p.03 所称 binocular stereo camera 允许 stereo matching，但视觉页未给 intrinsics、baseline、reprojection error、timestamp/timecode或同步精度；
- 固定双臂 setup 和一台第三人称双目相机不等于一般多机 MotionFlow rig；
- camera-to-robot hand-eye transform 已预测量是作者事实，但没有看到 calibration procedure、误差或units；
- 夹爪/机器人动作成功并不能证明人手 MANO/stereo 轨迹对每个 frame准确。

## 5. 3D hand pose、轨迹、坐标和注入

### 5.1 视觉手部提取链

~~~text
left RGB -> WiLoR -> hand boxes / 3D hand shapes
  -> MANO -> 3D hand joints
  -> track hand centers / selected points across frames
right RGB -> invoked when accurate 3D information is needed
  -> stereo matching / 3D lifting of selected joints
  -> left/right hand trajectories and open/closed state
  -> simplify continuous trajectories into keyframes
  -> hand-eye transform camera frame to robot frame
  -> real-robot rollout verification / injection
~~~

第 04 页文字可见：

- WiLoR 检测左/右手 box；MANO 估计每帧的 3D hand shape；
- 先从 left RGB 观察，right view 只在需要准确 3D 时唤醒，作者称至少减半 stereo matching computation；
- 连续轨迹容易受左右分类和单目/手姿回归误差影响而 jitter/discontinuous，因此不直接逐帧注入；
- 通过 stereo matching 将选择的 hand joints / projected trajectory lift to 3D；
- open/closed state 由手接触object相关的视觉检测决定，不是触觉力传感。

### 5.2 Algorithm 1：3D Hand Pose Calculation

第 04 页右栏 Algorithm 1 可读到：

- 输入包含 3D hand shape、21个预定义3D hand joint的index array、wrist与fingertip相关index、chirality $c\in\{L,R\}$；
- 使用 MANO 将 hand shape 转换/索引出 3D joints；
- 由 wrist、index/ring/middle相关joint构造三个单位轴，以 cross product 形成最终 3D rotation；
- 输出为 3D hand pose / orientation。

unreadable at render：Algorithm 1 的完整变量上标、每个 joint index、向量中间式和精确返回符号无法在当前渲染分辨率下可靠逐字转录；因此不能以本包声称其 exact hand-frame convention 或 rotation column order。

### 5.3 关键帧与 action injection

第 05 页描述：

1. 将连续手部动作后处理为离散 keyframes；
2. 用 open/close end-effector state、局部极值或速度/加速度变化等 heuristic 自动抽取；
3. 将人手 keyposes 经过 hand-eye transform 转换到 dual-arm robot；
4. 用真实机器人逐步 replay/verification；作者文字称一次轨迹验证约需三分钟；
5. 对无效/不可达 pose、碰撞和不可靠轨迹进行修正，再写为 injected robot actions。

这是 human-to-robot action injection，不能被写成直接复制人手连续轨迹。机器人关节逆解、可达性、碰撞与夹爪差异仍是独立失败源。

## 6. 同步与异步：YOTO 里的真实语义

### 6.1 任务定义

Table II（p.07）可见：

| 任务 | Is synchronous? | manipulated objects | substeps | keyframes | avg duration s | categories | demonstrations |
|---|---|---:|---:|---:|---:|---:|---:|
| pull drawer | 否 | 2 | 6 | 10 | 42 | 9 | 243 |
| pour water | 否 | 2 | 6 | 11 | 53 | 3 | 162 |
| unscrew bottle | 否 | 1 | 5 | 12 | 51 | 13 | 54 |
| uncover lid | 是 | 1 | 3 | 7 | 27 | 6 | 45 |
| open box | 是 | 1 | 4 | 16 | 35 | 4 | 36 |

作者文字将前三项称为 strictly asynchronous bimanual tasks：机器人动作按左/右臂的时间顺序发生，任务时间线中可有一臂等待。后两项需要双臂同步配合，Table II 标为 synchronous。

> [!warning] 这不是相机同步术语
> YOTO 的 synchronous/asynchronous 指双臂任务动作调度，不描述双目相机的硬件帧同步，也不描述多视频 timestamp 对齐。不能把它用于 MotionFlow 的 PTS、Sampson offset、rolling shutter 或多摄像头同步结论。

### 6.2 motion mask 与 auto-rollout

第 05 页以 binary motion mask $C$ 表示第 $k$ 个 keyframe哪只机械臂在动；strictly asynchronous tasks 中，左/右臂 motion mask values alternate，synchronous tasks 中两臂对应值相同。

视觉可见的 Eq.(2) 将动作重组为左/右两条序列 $\tilde A^L,\tilde A^R$，按 $C_k^L,C_k^R$ 筛出实际需要驱动的 keyframe，并移除 unilateral waiting 时的冗余 keypose。

unreadable at render：Eq.(2) 中 $\tilde A^L,\tilde A^R,K$ 的精确上下标与等号右侧全部 index 集合较小；本包仅引用其按 motion mask 分流/删冗余 keyframes语义，不将近似符号当作原文精确算法。

## 7. 数据扩增、object point clouds 与验证

### 7.1 作者的 data proliferation 链

~~~text
one-shot teaching
  -> camera-to-robot refined keyframes
  -> automatic real-robot rollout verification
  -> task-relevant object point clouds
  -> rotations/translations / position-category variations
  -> adjust 6-DoF keyframes
  -> many verified training trajectories
  -> BiDP training
~~~

作者在 p.02/p.06 描述：

- auto-rollout verification 可快速产生可靠 training demonstrations；
- 物体 segmentation 通过 Florence-2 与 SAM2，初始从 left view取 mask，再用 stereo matching lift to point cloud；
- 3D geometric transformations 在 point-cloud level 变换 objects，并对应修改 action/keypose；
- p.06 文字称基于一个已教好任务可在约8小时收集约300 demos；
- p.08 文字称将 data volume扩至100倍，得到每任务约5K--24K trajectories（取决于原任务演示数）。

### 7.2 真实世界验证与扩增的边界

| 环节 | 作者事实 | 不可证明的事项 |
|---|---|---|
| auto-rollout | p.05/6主张真实机器人验证 | 不是每个synthetic geometric variation都真实执行 |
| geometry transform | object cloud在可达区域内变换 | 不能超过机器人可达范围、不得违反image perspective；论文文字承认限制 |
| objects | Fig.4/10 收集日常物体尺寸和类别 | 不等于开放世界物体分布 |
| verification | Fig.12示意pre-fixed placement/proxy range | 未见每个位置的独立成功率/安全证明 |

### 7.3 Table I：采集/扩增时间

视觉可读 Table I（p.06）：平均完成时间，三个任务各 10 valid trials。

| 方法 | operators | arms | pull drawer s | pour water s | unscrew bottle s |
|---|---:|---:|---:|---:|---:|
| Master-Slave | 2 | 2 | 204.8 | 226.2 | 247.9 |
| Drag&Drop | 2 | 1 | 100.7 | 115.4 | 123.6 |
| Auto-Rollout | 1 | 1 | 41.5 | 52.1 | 51.4 |
| Geo-Trans | 1 | 0 | 1.5 | 1.5 | 1.0 |

该表比较的是作者设定的三类采集/扩展操作时间，不是机器人任务成功率，也不是端到端训练成本。

## 8. BiDP：object-centric bimanual diffusion policy

### 8.1 observation/action

第 17 页 Appendix A 可读：

| 每臂数据 | 维度 | 视觉可读组成 |
|---|---:|---|
| proprioception | 13-D | 3D end-effector position、6D orientation（rotation matrix two columns）、3D gravity direction、gripper openness scalar |
| action | 7-D | 3D end-effector position offset、3D angular velocity axis-angle、continuous gripper action |

作者将 observation horizon 设为1；left arm initial state作为network input，right arm initial state在每任务内固定。strictly asynchronous tasks prediction horizon为 $K$，synchronous tasks为 $2K$（页面可见；具体action packing仍应核对源代码）。

### 8.2 Diffusion policy 可见公式

第 06 页 Eq.(3) 表示从 noisy action $\tilde A_k^t$ 以 denoising network $\epsilon_\theta(\tilde O_k,\tilde A_k^t,t)$ 迭代得到 $\tilde A_k^0$；视觉可读为 DDIM-style reverse update，含 $\alpha,\gamma,\mathcal N(0,\sigma^2,I)$。

可安全记录的语义式为：

$$
\tilde A_k^{t-1}
\leftarrow
\alpha\left(
\tilde A_k^t
-\gamma\,
\epsilon_\theta(\tilde O_k,\tilde A_k^t,t)
\right)
+\mathcal N(0,\sigma^2,I).
\tag{Y3-semantic}
$$

> [!warning] 视觉读取不确定
> Eq.(3) 的 noise 项究竟位于 $\alpha$ 括号内还是外、以及精确系数定义在当前render中不够可靠。本式仅表达可见的 DDIM-style denoising 角色；若后续实现，应回到原PDF/代码核对精确 update。

### 8.3 BiDP architecture / action reorganization

作者可见描述：

- policy只消费 task-relevant object point clouds，而不是整幅RGB；
- 使用 SIM(3)-equivariant PointNet++ encoder，4 layers、hidden dimensionality 128；
- image feature经 positional embedding 和 FiLM layers；policy network使用 convolutional U-Net；
- DDIM scheduler 8 denoising iterations，而不是典型 DDPM 可达 100步；
- actions/observations据称先被处理为尺度和位置不变，再由 SO(3)-equivariant modulation处理；
- 根据 motion mask 将双臂 action重排成 time-ordered single-arm actions，去除unilateral冗余。

unreadable at render：SIM(3)/SO(3) equivariance 的全部网络层顺序、FiLM条件公式与 U-Net channels未在当前页图像中完整给出，不能据此复刻架构。

## 9. 训练、baselines、任务与指标

### 9.1 训练可见设置

| 项 | 视觉证据 |
|---|---|
| expanded data | 文字提及 ×100、×500；first two tasks与last three tasks训练设置不同 |
| full expanded training | first two tasks 500 epochs，last three 1000 epochs；batch size 64 |
| under-expanded data | p.17 文字称 first two / last three tasks为 2000 / 4000 epochs |
| point cloud size | 1024 points足够；2048或更多提升很小但增加存储/训练成本 |
| hardware | GeForce RTX 3090 Ti、24 GB memory（p.17） |
| evaluation | 每real-world run随机初始化物体位置、数十episodes；记录 average length和success rate |

### 9.2 可见 baseline 定义

| Baseline | 作者图像中可见的区别 | 证据边界 |
|---|---|---|
| ACT | 2D RGB image / ResNet visual encoder | 不同observation modality |
| DP | modified diffusion policy，point clouds+encoder | 细节依赖作者改造 |
| DP3 | simpler point-cloud diffusion policy | 具体code版本未核对 |
| EquiBot | point cloud observation、预测连续un-decomposed 7-DoF action per arm | 作者称不考虑multi-task bimanual coordination |
| BiDP | pure object cloud、sparse keys、reorganized action、geometric transforms | 多项策略联合，非单一模块 |

### 9.3 Table III：pull drawer 的逐策略叠加

Table III（p.08）以 pull drawer 243 episodes 训练所有模型，列为 pure object observation、sparse keyframes、reorganize action space、geometric transforms。

| Id | Success / 54 | Success rate | Avg length |
|---:|---:|---:|---:|
| 1 | 13/54 | 24.1% | 3.54 |
| 2 | 26/54 | 48.1% | 3.80 |
| 3 | 28/54 | 51.9% | 4.15 |
| 4 | 31/54 | 57.4% | 4.31 |
| 5 | 33/54 | 61.1% | 4.48 |
| 6 | 42/54 | 77.8% | 5.15 |
| 7 | 43/54 | 79.6% | 5.31 |

unreadable at render：各 Id 四列 checkmark 的完整组合在当前页字号较小，不能安全逐格转录；数值行清晰可读。可见作者叙述把 id-1、id-2、id-4、id-6分别作为纯观测、稀疏关键帧、动作重组、几何变换的主要反事实，但确切tick矩阵应在后续源文核验。

### 9.4 Table V / VI：汇总成功率

| 方法 | 五任务 in-distribution average success rate |
|---|---:|
| ACT | 5.7% |
| DP | 15.8% |
| DP3 | 19.4% |
| EquiBot | 23.4% |
| BiDP | 76.8% |

| 方法 | Table VI OOD average success rate |
|---|---:|
| ACT | 0.0% |
| DP | 0.0% |
| DP3 | 0.0% |
| EquiBot | 8.8% |
| BiDP | 35.0% |

视觉读取不确定：p.09 Table IV 和 Table VI 的每个任务/子步骤完整细胞极密，在当前 render中无法安全逐个转录；本包记录清晰的汇总 Table V、VI 数值及其页面位置，不编造不可读的细胞。

页面 10 文本同时出现 BiDP success rate nearly 60% 的概述，与 Table V 的 76.8% 汇总不同。视觉页未说明二者是否使用不同aggregation；本包不自行协调为同一个数字。

## 10. 作者报告的真实机器人结果、失败与限制

### 10.1 可见真实机器人证据

- Fig.7（p.10）：五个任务的真实双臂 rollout；颜色区分 left/right/both arms，箭头为人为加的运动趋势。
- Fig.8（p.11）：reorient pen（asynchronous contact-rich）与 flip basket（synchronous non-prehensile）的人手提取与双臂rollout。
- Figs.13--14（p.20）：第三人称真实机器人 rollout montage，含两项新任务。
- Fig.15（p.21）：所有五任务的失败案例图；p.21--22文字逐项描述物体错放、碰撞、grasp失败、mouth未对准、盖子/翼打开失败等。

这些是作者提供的定性/部分成功率证据，不是安全认证、力量控制验证或对所有object/position的统计覆盖。

### 10.2 论文限制

p.11 limitation 可读：

1. vision-based hand trajectory extraction有固有误差，真实机器人仍需仔细检查/验证，可能要额外 manpower；
2. primary version 使用 fixed workbench，限制灵活性/可达性；
3. parallel gripper 不灵巧、功能有限；可未来替换多指手或力触觉；
4. 更难的双臂任务仍未探索，例如高度专门的tool-based manipulation、动态非准静态任务、人机交互等。

## 11. MotionFlow mapping 与 reject gates（建议，不是作者事实）

### 11.1 可直接借用的接口思想

| YOTO层 | MotionFlow可借鉴 | 不可直接复用 |
|---|---|---|
| binocular visual extraction | per-view observation、stereo 3D cue、hand/pose uncertainty | 人体全身 SMPL-X / 多目world |
| keyframe simplification | 帧级噪声到可审计稀疏事件的转换 | 不能删除动作关键时序/PTS |
| motion mask | 左/右通道的调度元数据 | 不代表多相机同步状态 |
| hand-eye transform | 明确 camera-to-robot coordinate contract | 不等于通过一次测量就无误差 |
| auto-rollout verification | human/video prior必须在机器人上验证 | 不能绕过安全gate |
| point-cloud transforms | object placement data augmentation | 不越过可达性、透视和碰撞边界 |

### 11.2 建议的 YOTOEvidencePacket

~~~yaml
schema_version: draft-yoto-visual-evidence-v1
video:
  left_pts:
  right_pts:
  stereo_sync_receipt:
  intrinsics:
  stereo_extrinsics:
human_hand:
  hand_model: MANO
  chirality:
  selected_joints_3d:
  trajectory:
  visibility:
  open_close_probability:
  render_quality:
object:
  mask_source:
  point_cloud:
  geometry_transform:
  reachable_area:
robot_mapping:
  hand_eye_transform:
  keyframes:
  motion_mask:
  ik_status:
  collision_check:
verification:
  rollout_trial_id:
  success:
  failure_reason:
provenance:
  vision_models:
  calibration:
  policy_checkpoint:
~~~

### 11.3 reject gates

| Gate | 必需证据 | 失败时 |
|---|---|---|
| stereo/time | left/right PTS、sync、intrinsics/extrinsics | 不lift为可信3D手轨迹 |
| hand pose | chirality、joint confidence、MANO/frame convention | 只保存2D/低置信候选 |
| camera-to-robot | hand-eye residual、unit、robot base convention | 禁止action injection |
| keyframe | temporal gap、velocity/acceleration、motion mask | 不删帧、不重排为robot action |
| robot safety | IK、reach、collision、gripper/object compatibility | 不执行auto-rollout |
| policy evidence | task/object split、training data provenance、OOD setting | 不把success率外推到新机器人/任务 |

### 11.4 最小验证路线

~~~text
timestamped calibrated stereo capture
  -> hand/object 3D extraction with per-frame quality
  -> camera-to-robot transform check on fixtures
  -> sparse keyframe proposal + motion mask
  -> sim / shadow reach-and-collision check
  -> supervised real-robot verification with stop gate
  -> only verified trajectories enter policy augmentation
  -> separate ID/OOD/object-placement evaluation
~~~

该路线是 MotionFlow/YOTO 后续建议，未在本包中执行。

## 12. 不能证明的事项与后续可引用结论

后续 YOTO Obsidian 深读笔记可以引用：

1. 作者展示了从一条第三人称双目人手视频到双臂关键帧、action injection、auto-rollout、point-cloud expansion和BiDP的完整框架；
2. 论文将前三个任务定义为严格异步、后两个定义为同步，但这是双臂动作调度语义；
3. 作者报告 BiDP 在其五任务 in-distribution汇总成功率76.8%、OOD汇总35.0%，并展示真实机器人rollout/失败案例；
4. 视觉/手轨迹、hand-eye、object segmentation、robot verification和policy仍有作者明示限制。

后续笔记不能引用为：

- YOTO已经完成 MotionFlow 多目人体动作提取；
- 双目 hand pose具有已验证的绝对世界尺度/相机时间同步；
- 机器人行为可安全迁移到任意硬件；
- 公式、algorithm index或Table IV所有细胞已在本 visual render 中逐字确认。

## 13. 页面可追溯引用速查

| 主题 | 优先页 |
|---|---|
| 问题/Abstract/Fig.1 | 01--02 |
| 总框架/硬件 | 03 |
| problem I-O、Algorithm1、手提取 | 04 |
| injection、motion mask、auto-rollout | 05 |
| Geo-Trans、BiDP、Eq.(3)、Table I | 06 |
| 任务定义、同步/异步、Table II | 07 |
| 扩增、ablation Table III、训练 | 08 |
| 详细结果 Tables IV--VI | 09 |
| in-distribution robot rollout | 10 |
| limitation、结论、两项新任务 | 11 |
| appendix architecture/training | 17 |
| object dimensions/轨迹 | 18--19 |
| additional rollouts/failures | 20--22 |

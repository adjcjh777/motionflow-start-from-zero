# MotionFlow 多目视频论文阅读地基

日期：2026-08-26  
项目边界：`D:\elf3-video-to-policy` 的单目视频 → GVHMR → GMR → MuJoCo/MJLab/BeyondMimic 工作流，目标是扩展到多目视频。  
证据级别：本轮完成论文/参考文献阅读、公开元数据核验和 Zotero 入库；没有复现论文模型、训练网络或做真实多目实验。

## 1. 六篇种子论文的定位

| 种子 | 真正解决的问题 | 对多目 MotionFlow 的价值 | 不能外推的结论 |
|---|---|---|---|
| GVHMR | 单目视频中用 Gravity-View 坐标恢复世界落地的人体动作 | 提供当前 MotionFlow 的单视角人体 ABI、相机轨迹入口和重力对齐表示 | 不同视角的 `smpl_params_global` 不能直接平均；每路有自己的首帧锚点、原点和水平朝向 |
| HumanMM | 编辑切镜的长视频中跨 shot 连续恢复世界坐标动作 | 提供 shot 检测、Masked LEAP-VO、跨 shot 朝向/姿态对齐和轨迹精修 | `multi-shot` 不是同步多相机；其相机内参不变、切镜瞬间人体平移不变等假设不能直接替代多目标定 |
| MAMMA | 同步、已标定多相机下的无标记多人 SMPL-X 动捕 | 最直接提供 512 个密集地标、跨视角关联、三角化、共享 SMPL-X 分阶段拟合 | 不支持未知时间偏移；论文的 0.862 mm 是相对 MoSh++ 的差值，不是绝对误差小于 1 mm |
| PARE | 单张图像中对遮挡更鲁棒的 SMPL 人体回归 | 给各视角独立前端提供 part-aware 遮挡处理思路 | 单图回归没有共享世界、多目身份、同步和跨视角几何 |
| DPVO | 稀疏 patch 跟踪、递归更新和可微 BA 的视觉里程计 | 是 GVHMR/WHAM 等世界坐标恢复的相机轨迹基础，也可作为每路相机前端 | 单目尺度不定，主要基于刚性场景；动态人体可污染 VO |
| RoboWheel | 单目/RGB-D HOI 视频 → 世界坐标重建 → 物理精修 → 跨形态重定向 → 仿真扩增 → 策略学习 | 是与 MotionFlow 系统级想法最接近的上游数据引擎之一 | 主体是手-物交互与机械臂/灵巧手；论文也承认灵巧手和 humanoid 的真实跨形态验证仍有限 |

## 2. 已入库的 20 篇核心相关工作

### 2.1 世界坐标 HMR 与相机-人体解耦

| 顺序 | Zotero key | 工作 | 阅读目的 |
|---:|---|---|---|
| 1 | `Q3CIYKVS` | WHAM: Reconstructing World-grounded Humans with Accurate 3D Motion | GVHMR/HumanMM 的共同技术祖先；重点读相机角速度、人体运动融合和 contact-aware trajectory refinement |
| 2 | `RDBMCWEU` | Decoupling Human and Camera Motion From Videos in the Wild (SLAHMR) | 读相对相机约束、人体运动先验和共享世界优化；最接近 `SharedWorldSMPLXFitter` 的目标函数地基 |
| 3 | `TEQDVTC5` | TRAM | 读人体双重遮罩、背景度量深度、相机尺度恢复和世界轨迹组合 |
| 4 | `UB6E66DM` | PACE | 对比“独立 SLAM 后投影”与“背景特征、相机和人体先验紧耦合 BA” |
| 5 | `EIFWKD23` | WHAC | 读无需传统迭代优化的 metric-scale 相机 + SMPL-X 联合恢复 |
| 6 | `7ZPRE52B` | Human Mesh Recovery From Multiple Shots | 严格理解跨切镜互补视角与同步多目几何的差别 |
| 7 | `H5392U2S` | LEAP-VO | 从 DPVO 的短时 patch 对应扩展到长时 point tracks、visibility 和 uncertainty |

### 2.2 多目身份、时空关联、三角化与共享人体拟合

| 顺序 | Zotero key | 工作 | 阅读目的 |
|---:|---|---|---|
| 8 | `4XECTVXX` | Fast and Robust Multi-Person 3D Pose Estimation From Multiple Views | 极线几何 + 外观 + cycle-consistent multi-way matching；先解决“各视角是谁” |
| 9 | `5FBXCCII` | 4D Association Graph | 统一单视图肢体解析、跨视角匹配和相邻帧跟踪；注意其时间维不等于未知跨机 offset |
| 10 | `BWIB3UIQ` | Learnable Triangulation of Human Pose | 置信度加权可微代数三角化和 volumetric triangulation；支撑不平均 per-view global 的设计 |
| 11 | `WC9WSCGY` | Look Ma, no markers | 密集概率地标 + 不确定性 + 参数人体拟合；可优化外参，但不证明异步同步 |
| 12 | `WGM9H7NS` | Multiple View Geometry Transformers (MVGFormer) | 显式无学习几何模块与学习式外观模块交替，重点看新相机布局泛化 |
| 13 | `U4J6UW73` | AvatarPose | 稀疏多目近距离多人交互；用个性化 avatar、RGB/silhouette/collision loss 绕开失效的 2D joints |
| 14 | `3YNNWPAC` | Epipolar Transformers | 在 2D detector 内沿极线传递跨视角特征，作为原生多目视觉前端路线 |

### 2.3 视频到机器人、重定向与策略学习

| 顺序 | Zotero key | 工作 | 阅读目的 |
|---:|---|---|---|
| 15 | `4CHLW9L4` | DROID-SLAM | DPVO/LEAP-VO/TRAM/HaWoR 的 SLAM 基线；读 recurrent update 与 Dense BA |
| 16 | `RTY5PR6T` | HaWoR | 动态手区同时遮罩图像与 DBA confidence map；读世界空间动态前景 VO 的处理 |
| 17 | `YSRCS2YU` | Video2Policy | 最接近“互联网视频 → 仿真任务 → RL → Sim2Real”的系统竞争工作；其路径不是人体动作重定向 |
| 18 | `GRN6NVAM` | You Only Teach Once (YOTO) | 双目人类示范 → 双手 3D 轨迹/关键帧 → 双臂 IK → diffusion policy |
| 19 | `7C5PJZZ6` | ManipTrans | 人体手-物动作 → 跨形态重定向 → 通用 imitator + 接触约束 residual RL |
| 20 | `CAYH66GF` | BeyondMimic | 已重定向机器人动作 → motion tracking → guided diffusion → 真实 humanoid；不负责视频或 GMR |

## 3. 文献给出的关键边界

1. **同步多目、编辑切镜、多个动作实例不是同一个问题。**
   - MAMMA、MVPose、4D Association、Learnable Triangulation、MVGFormer、AvatarPose、Epipolar Transformers默认同步且已标定。
   - HumanMM 与 Human Mesh Recovery From Multiple Shots处理的是时间连续动作上的编辑切镜。
   - 多个不同视频中的相同动作实例不能当作同一时刻的多相机观测。

2. **未知跨机时间偏移仍是 MotionFlow 的独立缺口。**
   - 4D Association 的时间边仅连接上一帧与当前帧。
   - Look Ma 可优化外参，但没有证明未知 offset 恢复。
   - 因此 PTS、音频/硬件触发、Sampson 代价与动作相位的同步模块不能被这些论文替代。

3. **融合应发生在共享观测/共享人体模型，而不是 per-view global 输出。**
   - 推荐优先级：原始 2D/confidence 或密集 landmarks → 身份关联 → 三角化 → 共享世界 SMPL-X 拟合。
   - 每路 GVHMR 的 global 坐标系不同；简单平均 root、global orientation、body pose 或 betas 没有几何保证。

4. **相机轨迹必须显式处理动态人体污染和尺度。**
   - DPVO/DROID-SLAM 是基础。
   - TRAM、HumanMM、HaWoR 分别给出人体 mask、长时 point track、DBA confidence mask 与 metric depth 的不同组合。

5. **最接近的系统工作不等于完全重复。**
   - RoboWheel：手-物 HOI、机械臂/灵巧手为主；humanoid 验证有限。
   - Video2Policy：重建物体、尺度、6D pose 和任务，不自动重定向人体轨迹。
   - BeyondMimic：从机器人自由度参考动作开始，不解决视频恢复。
   - MotionFlow 可将贡献放在“完整、可复现、故障可见的视频到全身 humanoid 策略工作流”，而不是宣称新的多目 HMR 单点算法。

## 4. 建议的免训练多目 MVP

```text
多相机视频 + 真实 PTS + K/D/extrinsics
    -> 每视角人物检测/跟踪、2D joints 或 dense landmarks、GVHMR incam 输出
    -> 跨机时间同步与 stale/unknown 门禁
    -> 跨视角身份关联（MVPose / 4D Association）
    -> 置信度加权三角化（Learnable Triangulation 的代数分支）
    -> 共享世界 SMPL-X 拟合（MAMMA / SLAHMR / Look Ma 的因子设计）
    -> temporal + ground + contact refinement
    -> HumanMotionIR -> GMR -> MuJoCo/MJLab -> BeyondMimic policy
```

第一版建议限定为：固定、已标定、硬件同步或近同步的 2-4 目，单人、无遮挡到中等遮挡、统一帧率；先证明 detected 2D 下的几何收益，再扩展到多人、异步和动态相机。

## 5. 最小实验矩阵

| 变量 | 基线/消融 |
|---|---|
| 视角 | 单最佳视角、reference-view GVHMR、2/3/4 目 DLT、view dropout |
| 同步 | 真 PTS、注入整数 offset、未知 offset 恢复、超阈值 fail-closed |
| 前端 | DPVO、Masked DPVO、LEAP-VO、metric-depth scale |
| 融合 | joints-only、DLT + reference pose、shared SMPL-X full refit |
| 遮挡 | 无遮挡、局部截断、多人近接触、全身短时消失 |
| 评测 | 2D reprojection、MPJPE/PA-MPJPE/PVE、RTE/ROE、jitter、foot sliding/contact、GMR 后机器人 tracking error |

必须分别报告：论文声明、源码审计、本地 smoke、受控合成实验、真实多目视频和真实机器人证据；前四者不能替代后两者。

## 6. Zotero 入库验收

- 目标：`F:\ZOTERO` / collection `Motionflow` / key `HIPIKKD4`。
- 新增：20 个有效父条目，类型为 17 个 conference paper、1 个 journal article、2 个 preprint。
- 附件：20/20 均有 Zotero 管理的 PDF 子附件。
- 去重：写入前按 DOI、arXiv ID 和规范化标题检查整个 Zotero 库，命中 0。
- 验收：父条目 20/20、作者数 20/20、DOI/arXiv 20/20、collection membership 20/20、PDF SHA-256 20/20。
- 最终 `Motionflow` 有效父条目数：26（6 个种子 + 20 个新增）。
- 机器可审计明细：`output/motionflow-zotero-import-audit-2026-08-26.json`。

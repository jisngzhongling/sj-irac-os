# 商标蒋助手 · SJ-IRAC OS

蒋钟灵维护的中国商标争议分析插件。**v3.9.1** 支持案件研判、证据整理、类案核对和代理文书起草。

[下载插件 ZIP](https://github.com/jisngzhongling/sj-irac-os/releases/download/v3.9.1/SJ-IRAC-OS-v3.9.1.zip) · [查看发布记录](https://github.com/jisngzhongling/sj-irac-os/releases) · [法源台账](skills/instructions/references/legal-register.md)

## 开始使用

从 Releases 下载对应版本的插件包。在支持 ZIP 导入的插件管理界面选择添加 ZIP，导入后在新会话中调用“商标蒋助手”。如使用源码，插件根目录包含 `plugin.json`、`.codex-plugin/`、`assets/` 和 `skills/`。脚本使用 Python 3 标准库。

可用虚构示例试运行。

> 我在整理一件商标异议。初审公告日是 2026 年 12 月 28 日，拟在 2027 年 1 月提出。请分开说明异议期限、实体依据和需要核实的材料，暂不起草文书。

## 五个入口

| 入口 | 用途 |
| --- | --- |
| [案件分析](skills/instructions/SKILL.md) | 确定程序、版本、证据缺口与风险，按争点执行 SJ-6、S1—S11 和 IRAC |
| [媒体报道](skills/case-media/SKILL.md) | 核对首发来源，追查原裁文，提取证据线索 |
| [商标局及法院裁文](skills/case-ruling/SKILL.md) | 混合导入，按案型、法条、关键词与原句归类，比较有利与相反案例 |
| [本地参考资料](skills/case-local/SKILL.md) | 总结观点、证明逻辑、适用范围和引用限制 |
| [文书起草](skills/trademark-case-agent/SKILL.md) | 按指定范围起草理由书、证据目录或材料目录，核对模板与证据编号 |

## 法律版本与适用时间

本版法源核验至 2026 年 12 月 30 日。2026 年修订《商标法》、国家知识产权局第 712、713 号公告及法释〔2026〕22 号均自 2027 年 1 月 1 日起施行。此前不提前适用。跨期案件应按争点区分行政办理、法院审理和期限计算，保留原案适用的法律版本。

- [新旧法衔接与法院选法](skills/instructions/references/20_新旧法时间效力与过渡规则.md)
- [第 712、713 号公告的办理规则和中止审查矩阵](skills/instructions/references/cnipa-712-713.md)
- [中华人民共和国商标法](https://www.cnipa.gov.cn/art/2026/6/26/art_95_206942.html) · [业务处理办法](https://www.cnipa.gov.cn/art/2026/12/30/art_74_209935.html) · [指南修改决定](https://www.cnipa.gov.cn/art/2026/12/30/art_74_209936.html) · [时间效力司法解释](https://www.court.gov.cn/zixun/xiangqing/521431.html)

## 数据与使用边界

本仓库提供插件源码、规则、校验脚本及空白模板，不包含个人案件库、聊天记录、账号授权或定时任务。公开版本的模板已清理作者和最后编辑者字段，文件校验值见[模板清单](skills/trademark-case-agent/references/template-manifest.json)。导入副本不会同步维护者账号中的自动化任务。联网检索、文件读写、归档和定时更新依赖运行环境及实际授权。

请勿在公开 Issue、讨论或提交中附上客户原始材料、身份信息、联系方式或未公开裁文。正式办理前请核对原始档案、有效法源、送达记录和期限。分析结果供专业人员复核，不代表主管机关结论。

## 许可

仓库代码沿用 [MIT 许可证](LICENSE)。官方法律文本、办事书式及第三方材料按各自来源和适用规则使用。

# ShaderGlass 1.3.2 多语言版（Windows x64）

简体中文版保持原样；多语言版在编译时加入独立词表，不用补丁，也无需选择语言。请到 [Releases](https://github.com/QianLieXian/ShaderGlass-chinese/releases) 下载与语言对应的 `SG-1.3.2-地区-语言.exe` 后直接运行。

| 代号 | 语言 | 说明 |
| --- | --- | --- |
| CN | 简体中文 | 原简体中文版 |
| TW | 繁體中文 | 測試翻譯 |
| JP | 日本語 | 試験翻訳 |
| KR | 한국어 | 시험 번역 |
| RU | Русский | Тестовый перевод |
| FR | Français | Traduction en test |
| DE | Deutsch | Testübersetzung |
| ES | Español | Traducción en pruebas |
| BR | Português (Brasil) | Tradução em teste |
| TR | Türkçe | Deneme çevirisi |

英文是 [官方版](https://github.com/mausimus/ShaderGlass/releases/tag/v1.3.2) 的界面语言，不另外做重复版本。除简体中文外，本项目新增译文均为测试翻译，如遇不准确、显示方框或排版问题，请在 [Issues](https://github.com/QianLieXian/ShaderGlass-chinese/issues) 附语言、系统版本、显示缩放比例及截图。

覆盖菜单、对话框、动态菜单、着色器库已有分类译名、常见报错和应用内按钮。第三方着色器名称、参数描述、文件里的参数键、Windows 系统对话框以及在线手册保留原样。Windows 的东亚字体支持取决于系统已安装字体和语言功能。

## 构建和验证

1. 从相应 Release 标签拉取完整源码。依赖 Visual Studio 2022 的 C++ 桌面开发组件、Windows 11 SDK 和 Python 3；GPL-3.0 授权与上游相同。
2. 在源码根目录执行 `python -X utf8 localization/build_locale.py --check` 检查词表。每种语言使用独立的干净检出，例如 `python -X utf8 localization/build_locale.py --stage JP`，简体中文使用 `--stage CN`，不会改动原始中文文件。
3. 执行 `msbuild ShaderGlass.sln /m /p:Configuration=Release /p:Platform=x64`。输出为 `x64/Release/ShaderGlass.exe`。
4. 执行 `python -X utf8 localization/check_windows.py x64/Release/ShaderGlass.exe JP` 验证实际窗口的菜单、控件文本及适用的控件尺寸。Windows 10/11 支持范围与上游一致；不同显卡的捕获行为不属于语言测试。

## 实测截图

以下为从正式 Release 下载、校验 SHA-256 后，在 Windows 中打开着色器库的实际画面。每个链接打开原图。

- [简体中文](../images/shaderglass-1.3.2-cn.png)
- [繁體中文](../images/shaderglass-1.3.2-tw.png)
- [日本語](../images/shaderglass-1.3.2-jp.png)
- [한국어](../images/shaderglass-1.3.2-kr.png)
- [Русский](../images/shaderglass-1.3.2-ru.png)
- [Français](../images/shaderglass-1.3.2-fr.png)
- [Deutsch](../images/shaderglass-1.3.2-de.png)
- [Español](../images/shaderglass-1.3.2-es.png)
- [Português (Brasil)](../images/shaderglass-1.3.2-br.png)
- [Türkçe](../images/shaderglass-1.3.2-tr.png)

![ShaderGlass 1.3.2 日本語版](../images/shaderglass-1.3.2-jp.png)

[统一下载 ShaderGlass 1.3.2 多语言版](https://github.com/QianLieXian/ShaderGlass-chinese/releases/tag/v1.3.2-i18n.1)。GitHub 在下载时可能把语言名称中的非 ASCII 字符移除或转写，Release 页面仍显示原语言标签。校验 SHA256SUMS.txt 时请使用下载的实际文件名，不要先改名。

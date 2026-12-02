; 跟谱听 score-sync-guide · Windows 打包原型 · Inno Setup 脚本
;
; 状态：草稿，未编译过。需在 GitHub Actions 的 Windows runner 上用
; Inno Setup 6 的 ISCC 编译（workflow 里装）。第一次编译很可能报错，
; 报错信息就是下一轮要修的东西。
;
; 设计：
; - 按用户安装（PrivilegesRequired=lowest），不用管理员权限，装到
;   {autopf}\ScoreSyncGuide；卸载入口由 Inno Setup 自动写进控制面板。
; - 安装内容全部来自 workflow 准备好的 staging 目录（见 workflow）：
;   staging\python       嵌入式 Python 3.14.0（含已装好的依赖）
;   staging\ffmpeg       ffmpeg / ffprobe（gyan.dev essentials）
;   staging\score-sync-guide   上游固定提交的 skills/score-sync-guide
;                              与 examples/mahler6（仅 JSON 示例数据）
;   staging\launcher.py  只用标准库的入口 / 自检工具
;   staging\README-打包原型.md  本原型说明
; - 不含任何录音、谱面、视频。没有代码签名，SmartScreen 会提示，是已知的。

#define AppVersion "0.1.0-prototype"
#define AppName "跟谱听 score-sync-guide"
#define UpstreamCommit "8f65bb206e78c40ab3f6f522617a44014ac283bf"

[Setup]
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=跟谱听打包原型（非官方）
AppPublisherURL=https://github.com/Qiushuii/score-sync-guide
AppSupportURL=https://github.com/Qiushuii/score-sync-guide
DefaultDirName={autopf}\ScoreSyncGuide
DefaultGroupName=跟谱听 score-sync-guide
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2/ultra64
SolidCompression=yes
OutputBaseFilename=ScoreSyncGuide-Setup-0.1.0-prototype
UninstallDisplayName={#AppName} {#AppVersion}（打包原型）
; 原型阶段不写注册表、不改系统 PATH、不设文件关联，卸载即删干净。

[Files]
; 注意：Inno Setup 的相对路径以脚本所在目录（packaging/）为基准，
; staging 在仓库根目录，所以这里必须写 ..\staging\...（2026-12-02 修）。
Source: "..\staging\launcher.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\staging\README-打包原型.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\staging\python\*"; DestDir: "{app}\python"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\staging\ffmpeg\*"; DestDir: "{app}\ffmpeg"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\staging\score-sync-guide\*"; DestDir: "{app}\score-sync-guide"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\跟谱听 - 环境自检"; Filename: "{app}\python\python.exe"; Parameters: """{app}\launcher.py"" doctor"; WorkingDir: "{app}"
Name: "{group}\跟谱听 - 新建项目"; Filename: "{app}\python\python.exe"; Parameters: """{app}\launcher.py"" new-project"; WorkingDir: "{app}"
Name: "{group}\跟谱听 - 使用指南 (SKILL.md)"; Filename: "{app}\score-sync-guide\SKILL.md"
Name: "{group}\卸载 跟谱听"; Filename: "{uninstallexe}"

[Run]
; 装完默认不勾选自检：用户自己从开始菜单打开，避免安装程序收尾时弹黑窗口吓到人。
Filename: "{app}\python\python.exe"; Parameters: """{app}\launcher.py"" doctor"; Description: "运行环境自检（检查 Edge、ffmpeg、NVIDIA）"; Flags: postinstall unchecked skipifsilent

[Code]
function FileExistsSafe(const Path: String): Boolean;
begin
  Result := FileExists(Path);
end;

function EdgeInstalled(): Boolean;
begin
  Result := FileExistsSafe(ExpandConstant('{pf32}\Microsoft\Edge\Application\msedge.exe'))
    or FileExistsSafe(ExpandConstant('{pf}\Microsoft\Edge\Application\msedge.exe'));
end;

function InitializeSetup(): Boolean;
var
  { GetSpaceOnDisk 的 var 参数是 Cardinal，不是 Integer 也不是 Int64；
    Pascal Script 里 var 参数必须严格匹配类型，传错就会报 Type mismatch。 }
  FreeSpace, TotalSpace: Cardinal;
begin
  Result := True;
  { Edge 是上游渲染用的无头浏览器，缺了后面一定跑不起来，先提示。 }
  if not EdgeInstalled() then
    MsgBox('没有检测到 Microsoft Edge。' + #13#10 +
      '跟谱听渲染需要系统自带的 Edge（无头模式），请先从微软官网安装 Edge 再继续。' + #13#10 +
      '你也可以先装完本安装包，装好 Edge 后再从开始菜单运行“环境自检”。',
      mbInformation, MB_OK);
  { 长视频渲染要几十 GB 暂存空间，低于 20 GB 就提醒一句，不拦截。
    注意：GetSpaceOnDisk 第二个参数传 True 时 FreeSpace 单位是 MB，
    所以 20 GB 对应 20 * 1024，不是字节数 20 * 1024 * 1024 * 1024。 }
  if GetSpaceOnDisk(ExpandConstant('{autopf}'), True, FreeSpace, TotalSpace) then
    if FreeSpace < 20 * 1024 then
      MsgBox('系统盘剩余空间不足 20 GB。渲染长视频需要预留几十 GB，' +
        '建议先清理磁盘或把项目目录放在空间更大的盘上。',
        mbInformation, MB_OK);
end;

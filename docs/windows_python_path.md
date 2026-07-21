# Windows Python PATH

Python 仅用于运行可选的路线诊断工具，游戏内模组不依赖 Python。推荐安装 Python 3.11 或更高版本，并在安装器中勾选 `Add python.exe to PATH`。

重新打开 PowerShell 后验证：

```powershell
python --version
pip --version
```

已安装但命令不可用时，将 Python 安装目录及其 `Scripts` 子目录加入用户 `Path`，例如：

```text
C:\Users\<用户名>\AppData\Local\Programs\Python\Python312\
C:\Users\<用户名>\AppData\Local\Programs\Python\Python312\Scripts\
```

项目环境：

```powershell
cd "C:\Users\lenovo\Documents\New project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
sts2-auto-route --config config.example.toml --mock --dry-run
```

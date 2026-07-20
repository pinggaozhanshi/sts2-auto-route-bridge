# Windows Python PATH Setup

本项目需要标准 Python 3.11 或更高版本。不要使用 MySQL Workbench、MySQL Shell 等软件自带的嵌入式 Python。

## 推荐安装方式

1. 打开 https://www.python.org/downloads/windows/
2. 下载 Python 3.12 或 3.11 的 Windows installer。
3. 运行安装器时，勾选 `Add python.exe to PATH`。
4. 点击 `Install Now`。
5. 关闭并重新打开 PowerShell。

验证：

```powershell
python --version
py --version
```

只要其中至少一个能显示 Python 3.11+，就可以继续。

## 如果已经安装但没进 PATH

常见安装目录：

```text
C:\Users\<你的用户名>\AppData\Local\Programs\Python\Python312\
C:\Users\<你的用户名>\AppData\Local\Programs\Python\Python312\Scripts\
```

手动添加：

1. 开始菜单搜索 `环境变量`。
2. 打开 `编辑系统环境变量`。
3. 点击 `环境变量`。
4. 在用户变量里选中 `Path`，点击 `编辑`。
5. 新增上面两个目录。
6. 一路确定保存。
7. 重新打开 PowerShell。

验证：

```powershell
python --version
pip --version
```

## 项目启动

```powershell
cd "C:\Users\lenovo\Documents\New project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy config.example.toml config.toml
sts2-auto-battle --config config.toml --collector mock --planner heuristic --dry-run
```

如果 PowerShell 不允许激活虚拟环境，执行一次：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

然后重新运行：

```powershell
.\.venv\Scripts\Activate.ps1
```

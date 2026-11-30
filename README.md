# GSZ

任选以下一种包管理器安装：

```bash
pip install 'git+https://github.com/xr1s/gsz'
```

```bash
uv add 'git+https://github.com/xr1s/gsz'
```

```bash
pdm add 'git+https://github.com/xr1s/gsz'
```

```bash
poetry add 'git+https://github.com/xr1s/gsz'
```

## 命令行工具

`tools` 包提供基于本库的命令行工具。安装 dev 依赖组（`uv sync`）后运行：

```bash
python3 -m tools --help
python3 -m tools --base ../TurnBasedGameData book --help
```

`--base`（`-b`）指定游戏数据根目录，会自动识别原神、崩坏：星穹铁道和绝区零的数据。

## 成就工具

该命令从游戏数据中输出成就。

```bash
python3 -m tools --base ../TurnBasedGameData achievement --e-hkrpg-token @secret-file.txt
```

### 输出指定系列的成就

例如，列出「众秘探奇」系列下的成就：

```bash
python3 -m tools --base ../TurnBasedGameData achievement --e-hkrpg-token @secret-file.txt --series 众秘探奇
```

### 获取 token

`e_hkrpg_token` 用于身份认证，可以在浏览器中打开[米游社养成计算器](https://act.mihoyo.com/sr/event/cultivation-tool/index.html)，从 cookie 中获取。

### 传入 token

有两种方式提供 token。

直接作为命令行参数：

```bash
python3 -m tools --base ../TurnBasedGameData achievement --e-hkrpg-token YOUR_TOKEN
```

通过文件（更安全，推荐）：将 token 保存到文件中，用 @ 引用：

```bash
python3 -m tools --base ../TurnBasedGameData achievement --e-hkrpg-token @path/to/token-file
```

使用文件可以避免 token 留在 shell 历史记录中。

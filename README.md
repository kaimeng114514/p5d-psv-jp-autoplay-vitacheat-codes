# P5D PSV 日版自动演奏 金手指（VitaCheat）

《Persona 5 Dancing in Starlight》**日版卡带 / 日版数字版（PCSG01030，1.03）** 的
**自动演奏 / AUTO PLAY** VitaCheat 金手指。

> 已在实机验证：进入歌曲后会自动打歌，可随时在 VitaCheat 菜单里开启/关闭。

## 金手指文件

[`PCSG01030.psv`](PCSG01030.psv)

```text
# PCSG01030 女神异闻录5 舞动星夜 日版 1.03 自动演奏
_V0 自动演奏
$B200 00000000 00000000
$A100 0011A0EC 00001C00
```

## 安装

1. 确认已安装 **VitaCheat** 插件（`vitacheat.skprx` 已写入 `ur0:tai/config.txt`）；
2. 把本仓库的 `PCSG01030.psv` 复制到：

   ```text
   ux0:/vitacheat/db/PCSG01030.psv
   ```

3. **完全重启游戏**（让 VitaCheat 重新读取代码表）；
4. 进入游戏后，按 **`L` + 十字键右键** 打开 VitaCheat 菜单 → 选择 **代码列表** → 开启 **自动演奏**；
5. 进入任意歌曲 → 自动演奏生效。

关闭方法：再次按 **`L` + 十字键右键** 打开菜单 → **代码列表** → 关闭「自动演奏」，
然后重新进入歌曲即可恢复手动（关闭后不需要重启游戏，重进歌曲即生效）。

## 适用范围

| 游戏版本 | 是否可用 | 说明 |
|---|---|---|
| 日版 PCSG01030 **1.03** | ✅ 已验证 | 本仓库代码（偏移 `0x0011A0EC`） |
| 日版 PCSG01030 **1.00** | ✅ 理论可用 | 与亚洲版 1.00 代码逐字节相同，可直接用亚洲版代码（`0x0011B6FC`） |
| 亚洲版 PCSH10109 1.00 | ✅（原版代码） | 见原亚洲版代码 `$A100 0011B6FC 00001C00` |
| 美版/欧版 | ❓ 未验证 | 地址不同，需要按 [docs/REVERSE_ENGINEERING.md](docs/REVERSE_ENGINEERING.md) 的方法自行定位 |

> 注意：如果使用「重打包 eboot」（例如汉化补丁的 rePatch eboot，代码布局与官方 1.03 相同），
> 本代码同样有效（地址不变）。

## 原理（简述）

游戏里有一段判断「是否自动演奏」的分支指令：

```asm
ands r1, fp, #0x40
beq  0x8111A154        ; 不自动演奏时跳过
```

金手指把该 `beq`（条件跳转）覆盖为 `0x1C00`（等价于 `mov r0, r0` 的空操作），
从而**强制走自动演奏分支**。

- 亚洲版 1.00：该指令位于 `0x8111B6FC`
- 日版 1.00：与亚洲版同地址、同字节
- 日版 1.03：重新编译后地址变为 `0x8111A0EC`

地址是通过「48 字节机器码指纹」在日版 1.03 的 eboot 中精确匹配得到的，
详细过程与脚本见：

- [docs/REVERSE_ENGINEERING.md](docs/REVERSE_ENGINEERING.md)
- `tools/find_addr.py`（自动定位地址）
- `tools/eboot_autoplay_patch.py`（直接把补丁打进 eboot 的替代方案）

## 相关项目

- 日版卡带繁体中文汉化补丁：
  <https://github.com/kaimeng114514/p5d-psv-jp-retail-zh-hant-fan-localization-patch>

## 免责声明

仅供个人测试/学习使用。修改游戏内存属于非官方行为，请自行承担风险；
请勿用于商业用途。游戏版权归 ATLUS / SEGA 所有。

## 下载（GitHub Release）

- **发行版页面**：<https://github.com/kaimeng114514/p5d-psv-jp-autoplay-vitacheat-codes/releases/tag/v1.0.0>
- **金手指文件直链**：
  <https://github.com/kaimeng114514/p5d-psv-jp-autoplay-vitacheat-codes/releases/download/v1.0.0/PCSG01030.psv>

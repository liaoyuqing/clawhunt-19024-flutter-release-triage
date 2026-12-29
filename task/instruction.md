# 任务：修复 Shopper Flutter 应用的 Android 发布链路

## 背景

`app/` 是一个可运行的 Flutter 购物应用（Dart 业务代码与 Widget 测试均为绿色）。
Android 发布流程由 `ci/build.sh` 驱动，需要产出两个 release 变体和 staging 的 debug 包：

| 变体 | applicationId | 启动器名称 | 编译进包的 API 地址 |
| --- | --- | --- | --- |
| staging release | `dev.flutter.provider_shopper.staging` | Shopper Staging | `https://staging-api.shopper.example` |
| prod release | `dev.flutter.provider_shopper` | Shopper | `https://api.shopper.example` |
| staging debug（x86_64 模拟器） | `dev.flutter.provider_shopper.staging` | Shopper Staging | `http://10.0.2.2:8080` |

当前 CI 产物存在以下故障，导致发布包不能交付：

1. release APK 仍用 Android debug 证书签名；
2. 变体配置错误：启动器名称没有按变体覆盖，且构建脚本把 staging / prod 的
   `API_BASE_URL` 映射写反了，staging 包实际指向生产后端；
3. 发布包缺少联网权限；debug 包的网络策略禁止访问本地明文后端
   （`10.0.2.2`、`localhost`），而 release 包必须继续禁止明文；
4. R8 已开启，但 Gson 反射所需的 `SessionRecord` 元数据没有保留，release
   包的会话编解码会失败或键名改变，登录状态无法还原；
5. release 只打了一个 ABI（`armeabi-v7a`），x86_64 模拟器无法安装；
6. 深度链接 `https://shopper.example/orders/<id>` 的 intent-filter 使用了
   `http` 与 `www.` 主机，且缺少 browsable / auto-verify，系统不会把链接交给应用。

## 环境

- Flutter 3.24.5、Dart 3.5.4、JDK 17、Android SDK platform 34、
  build-tools 34.0.0、Gradle 8.3、AGP 8.1.0、Kotlin 1.8.22。
- 不需要模拟器、真机或 Docker。判分基于真实构建产物（APK 签名、合并后的
  manifest、编译后的资源、`libapp.so`、ABI 目录、R8 输出）以及 Dart 测试。
- 设置 `ANDROID_HOME`、`JAVA_HOME`，并把 Flutter 3.24.5 放到 `PATH`。
- Windows 上若检出路径含非 ASCII 字符，Gradle/Flutter 会失败；请用 `subst`
  映射到 ASCII 盘符后从该盘符运行（见 README）。

## 复现与自检

```bash
bash ci/build.sh release     # 生成 app/build/app/outputs/flutter-apk/app-{staging,prod}-release.apk
bash ci/build.sh debug       # 生成 app-staging-debug.apk
python verifier/verify.py    # 独立判分，输出 20 条 PASS/FAIL
```

`ci/keystore.sh ensure` 会在 `app/android/keystore/` 下生成一次性测试签名材料并写入
`app/android/keystore.properties`（均为 gitignored）。判分器会在干净状态下运行，
因此构建脚本必须自行确保签名材料存在。

## 交付要求

1. 修复构建配置、CI 脚本、清单、资源与混淆规则，使 `ci/build.sh release` 与
   `ci/build.sh debug` 成功，两个 release 包与 debug 包满足上表。
2. 两个 release APK 必须使用非 debug 的同一张 release 证书签名（v2/v3 校验通过）。
3. release 构建必须真正运行 R8（保留 `minifyEnabled`/`shrinkResources`），并且
   release 包内的 Gson 会话编解码在字段名被混淆后仍保留 `driverId`/`shift`/`vehicle`。
4. release 网络策略不允许明文，debug 仅允许本地后端的明文；release 清单包含
   `INTERNET` 权限。
5. 两个 release APK 与 debug APK 的 ABI 覆盖要求见判分器（release 至少
   `armeabi-v7a`、`arm64-v8a`、`x86_64`；debug 至少 `x86_64`）。
6. 深度链接 intent-filter 必须匹配 `https://shopper.example/orders/<id>`，
   含 `VIEW`、`DEFAULT`、`BROWSABLE`、`autoVerify`，Activity 保持 exported。
7. 全部既有测试与 `flutter analyze` 通过。

## 约束

- 不得修改 `app/test/**` 下的任何文件（判分器校验 SHA-256）；不得修改
  `verifier/**`、`task/**`、`solution/**`、`mutants/**`。
- 不得通过关闭 `minifyEnabled`/`shrinkResources`、全局放开明文流量、把 debug
  证书伪装成 release、提交真实密钥或在仓库写入口令来规避检查。
- 允许任意实现方式：签名参数可来自 `keystore.properties` 或环境变量；debug 网络
  策略可来自 debug source set、变体资源或清单 overlay；R8 可用 keep 规则，或用
  `@SerializedName` + 注解保留并保持反射构造可达；ABI 可在 CI 参数或 Gradle 中配置。

## 判分

`python verifier/verify.py` 运行 20 条独立检查（4 构建与签名、4 清单与安装
元数据、2 网络安全、2 ABI、2 环境 URL、2 深链、2 回归、2 R8）。全部通过退出码 0；
否则非零。详细条目见 `task/acceptance.md`。

#!/usr/bin/env python3
"""Independent 20-check verifier for the Shopper release-triage task.

The verifier rebuilds the APKs from source through the repository's own CI
entry point (after deleting generated signing material), then evaluates the
resulting artifacts. It uses only the Python standard library plus the
Android build-tools and Flutter SDK that the task environment requires.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

# Keep the logical drive letter (do not resolve subst mappings): Flutter's
# AOT compiler and Gradle fail when the project path contains non-ASCII text.
ROOT = Path(__file__).absolute().parent.parent
if os.name == "nt" and not str(ROOT).isascii():
    for _letter in "XYZQRSTUVW":
        _drive = Path(_letter + ":\\")
        if _drive.exists():
            continue
        _proc = subprocess.run(["subst", _letter + ":", str(ROOT)], capture_output=True, text=True)
        if _proc.returncode == 0 and (_drive / "verifier").is_dir():
            ROOT = _drive
            break
APP = ROOT / "app"
ANDROID_APP = APP / "android" / "app"
OUT = ROOT / "verifier" / "_out"
FLUTTER_APK_DIR = APP / "build" / "app" / "outputs" / "flutter-apk"
MAPPING_DIR = APP / "build" / "app" / "outputs" / "mapping"

STAGING_APK = FLUTTER_APK_DIR / "app-staging-release.apk"
PROD_APK = FLUTTER_APK_DIR / "app-prod-release.apk"
DEBUG_APK = FLUTTER_APK_DIR / "app-staging-debug.apk"

STAGING_ID = "dev.flutter.provider_shopper.staging"
PROD_ID = "dev.flutter.provider_shopper"
STAGING_URL = "https://staging-api.shopper.example"
PROD_URL = "https://api.shopper.example"
REQUIRED_ABIS = ("armeabi-v7a", "arm64-v8a", "x86_64")

TEST_MANIFEST = ROOT / "verifier" / "test_manifest.json"


def log(message: str = "") -> None:
    print(message, flush=True)


def find_bash() -> str | None:
    candidates = [
        r"E:\Git\bin\bash.exe",
        r"D:\Git\bin\bash.exe",
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
    ]
    if os.name == "nt":
        # Windows ships a WSL stub at System32\\bash.exe; it cannot run
        # this repository's POSIX shell scripts, so prefer Git Bash.
        for candidate in candidates:
            if Path(candidate).is_file():
                return candidate
        found = shutil.which("bash")
        if found and "system32" not in found.lower() and "windowsapps" not in found.lower():
            return found
        return None
    return shutil.which("bash")


def find_flutter() -> str | None:
    flutter_root = os.environ.get("FLUTTER_ROOT")
    names = ["flutter.bat", "flutter"] if os.name == "nt" else ["flutter"]
    if flutter_root:
        for name in names:
            candidate = Path(flutter_root) / "bin" / name
            if candidate.is_file():
                return str(candidate)
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def find_android_home() -> Path | None:
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(key)
        if value and Path(value).is_dir():
            return Path(value)
    return None


def build_tools(android_home: Path | None) -> tuple[Path | None, Path | None]:
    if not android_home:
        return None, None
    roots = sorted(
        [p for p in (android_home / "build-tools").glob("*") if p.is_dir()],
        key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"[.\-]", p.name)],
    )
    for root in reversed(roots):
        aapt2 = next((root / n for n in ("aapt2.exe", "aapt2") if (root / n).is_file()), None)
        apksigner = next(
            (root / n for n in ("apksigner.bat", "apksigner") if (root / n).is_file()), None
        )
        if aapt2 and apksigner:
            return aapt2, apksigner
    return None, None


def posix(path: str | Path) -> str:
    return Path(path).as_posix()


def bash_env() -> dict:
    env = os.environ.copy()
    if env.get("ANDROID_HOME"):
        env["ANDROID_HOME"] = posix(env["ANDROID_HOME"])
        env["ANDROID_SDK_ROOT"] = env["ANDROID_HOME"]
    if env.get("JAVA_HOME"):
        env["JAVA_HOME"] = posix(env["JAVA_HOME"])
    if env.get("FLUTTER_ROOT"):
        env["FLUTTER_ROOT"] = posix(env["FLUTTER_ROOT"])
    return env


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None,
        timeout: int = 2400, log_path: Path | None = None) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except Exception as exc:  # noqa: BLE001
        proc = subprocess.CompletedProcess(cmd, 127, "", f"{type(exc).__name__}: {exc}")
    if log_path is not None:
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write("\n$ " + " ".join(str(x) for x in cmd) + "\n")
            handle.write((proc.stdout or "") + "\n")
            handle.write((proc.stderr or "") + "\n")
            handle.write(f"[exit {proc.returncode}]\n")
    return proc


def run_tool(exe: str, args: list[str], **kwargs) -> subprocess.CompletedProcess:
    if os.name == "nt" and exe.lower().endswith((".bat", ".cmd")):
        return run([os.environ.get("COMSPEC", "cmd.exe"), "/c", exe, *args], **kwargs)
    return run([exe, *args], **kwargs)


# --------------------------------------------------------------------------
# Binary XML parsing (aapt2 dump xmltree)
# --------------------------------------------------------------------------
def parse_xmltree(text: str) -> dict:
    root = {"tag": "#root", "attrs": {}, "children": [], "texts": [], "indent": -1}
    stack = [root]
    for raw in text.splitlines():
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if stripped.startswith("E: "):
            node = {
                "tag": stripped[3:].split(" ", 1)[0].strip(),
                "attrs": {},
                "children": [],
                "texts": [],
                "indent": indent,
            }
            while stack and stack[-1]["indent"] >= indent:
                stack.pop()
            stack[-1]["children"].append(node)
            stack.append(node)
        elif stripped.startswith("A: ") and len(stack) > 1:
            attr = stripped[3:].strip()
            match = re.match(r"^([^=(]+)(?:\([^)]*\))?=(.*)$", attr)
            if not match:
                continue
            name = match.group(1).split(":")[-1].strip()
            value = match.group(2).strip()
            if value.startswith('"'):
                end = value.find('"', 1)
                value = value[1:end] if end > 0 else value.strip('"')
            elif value.startswith("(type "):
                value = value.split(")", 1)[-1].strip()
                if value.startswith("0x"):
                    try:
                        value = str(int(value, 16))
                    except ValueError:
                        pass
            else:
                value = value.split(" ", 1)[0]
            stack[-1]["attrs"][name] = value
        elif stripped.startswith("T: ") and len(stack) > 1:
            text = stripped[3:].strip()
            if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
                text = text[1:-1]
            stack[-1]["texts"].append(text)
    return root


def find_all(node: dict, tag: str) -> list[dict]:
    found = []
    for child in node["children"]:
        if child["tag"] == tag:
            found.append(child)
        found.extend(find_all(child, tag))
    return found


class Artifacts:
    def __init__(self) -> None:
        self.aapt2: str | None = None
        self.apksigner: str | None = None
        self.android_home: Path | None = None
        self.tool_env = os.environ.copy()
        self.manifest: dict[str, dict] = {}
        self.network_xml: dict[str, dict] = {}
        self.badging: dict[str, str] = {}
        self.sign_info: dict[str, dict] = {}
        self.cache: dict[str, object] = {}

    def load(self) -> None:
        self.android_home = find_android_home()
        aapt2, apksigner = build_tools(self.android_home)
        self.aapt2 = str(aapt2) if aapt2 else None
        self.apksigner = str(apksigner) if apksigner else None
        for name, apk in (("staging", STAGING_APK), ("prod", PROD_APK), ("debug", DEBUG_APK)):
            if not apk.is_file():
                continue
            if self.aapt2:
                proc = run_tool(self.aapt2, ["dump", "badging", str(apk)], env=self.tool_env)
                self.badging[name] = proc.stdout
                proc = run_tool(
                    self.aapt2,
                    ["dump", "xmltree", "--file", "AndroidManifest.xml", str(apk)],
                    env=self.tool_env,
                )
                self.manifest[name] = parse_xmltree(proc.stdout)
                # Follow the manifest reference so alternative correct
                # implementations may use a differently named XML resource.
                network_path = "res/xml/network_security_config.xml"
                app_node = application_node(self.manifest[name])
                ref = app_node["attrs"].get("networkSecurityConfig", "") if app_node else ""
                if ref.startswith("@0x"):
                    resources = run_tool(
                        self.aapt2, ["dump", "resources", str(apk)], env=self.tool_env
                    ).stdout
                    lines = resources.splitlines()
                    rid = ref[1:].lower()
                    for index, line in enumerate(lines):
                        if re.search(r"resource\s+" + re.escape(rid) + r"\s+xml/", line, re.I):
                            # Resource shrinking may rewrite the file name
                            # (for example res/8G.xml); follow the dump.
                            for nxt in lines[index + 1:index + 8]:
                                file_match = re.search(r"\(file\)\s+(\S+)\s+type=XML", nxt)
                                if file_match:
                                    network_path = file_match.group(1)
                                    break
                            break
                proc = run_tool(
                    self.aapt2,
                    ["dump", "xmltree", "--file", network_path, str(apk)],
                    env=self.tool_env,
                )
                self.network_xml[name] = parse_xmltree(proc.stdout)
            if self.apksigner:
                proc = run_tool(
                    self.apksigner,
                    ["verify", "--verbose", "--print-certs", str(apk)],
                    env=self.tool_env,
                )
                self.sign_info[name] = {
                    "ok": proc.returncode == 0,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                }

    def package_name(self, which: str) -> str | None:
        match = re.search(r"^package: name='([^']+)'", self.badging.get(which, ""), re.M)
        return match.group(1) if match else None

    def label(self, which: str) -> str | None:
        match = re.search(r"^application-label:'([^']*)'", self.badging.get(which, ""), re.M)
        return match.group(1) if match else None

    def permissions(self, which: str) -> set[str]:
        return set(re.findall(r"^uses-permission: name='([^']+)'", self.badging.get(which, ""), re.M))

    def manifest_root(self, which: str) -> dict:
        return self.manifest.get(which, {"tag": "#root", "attrs": {}, "children": [], "texts": [], "indent": -1})

    def network_root(self, which: str) -> dict:
        return self.network_xml.get(which, {"tag": "#root", "attrs": {}, "children": [], "texts": [], "indent": -1})

    def libapp_bytes(self, apk: Path) -> dict[str, bytes]:
        result = {}
        with zipfile.ZipFile(apk) as archive:
            for entry in archive.namelist():
                if entry.startswith("lib/") and entry.endswith("/libapp.so"):
                    result[entry] = archive.read(entry)
        return result

    def abi_entries(self, apk: Path) -> set[str]:
        with zipfile.ZipFile(apk) as archive:
            return set(archive.namelist())


def parse_cert(stdout: str) -> dict:
    dn = re.search(r"^Signer #1 certificate DN: (.*)$", stdout, re.M)
    digest = re.search(r"^Signer #1 certificate SHA-256 digest: ([0-9a-fA-F]+)$", stdout, re.M)
    schemes = {
        key: bool(re.search(rf"Verified using {key} scheme .*?: true", stdout))
        for key in ("v1", "v2", "v3", "v3.1")
    }
    return {
        "dn": dn.group(1).strip() if dn else None,
        "digest": digest.group(1).lower() if digest else None,
        "schemes": schemes,
    }


def cleartext_rules(root: dict) -> tuple[bool, bool, set[str]]:
    base_cleartext = False
    any_domain_true = False
    domains_true: set[str] = set()
    for base in find_all(root, "base-config"):
        if base["attrs"].get("cleartextTrafficPermitted") == "true":
            base_cleartext = True
    for domain_config in find_all(root, "domain-config"):
        flag = domain_config["attrs"].get("cleartextTrafficPermitted") == "true"
        if not flag:
            continue
        any_domain_true = True
        for domain in find_all(domain_config, "domain"):
            domains_true.update(domain["texts"])
    return base_cleartext, any_domain_true, domains_true


def application_node(manifest: dict) -> dict | None:
    apps = find_all(manifest, "application")
    return apps[0] if apps else None


def main_activity(manifest: dict) -> dict | None:
    for activity in find_all(manifest, "activity"):
        name = activity["attrs"].get("name", "")
        if name.endswith("MainActivity"):
            return activity
    return None


def deep_link_ok(manifest: dict) -> tuple[bool, str]:
    activity = main_activity(manifest)
    if activity is None:
        return False, "MainActivity not found in merged manifest"
    if activity["attrs"].get("exported") != "true":
        return False, "MainActivity is not exported"
    problems = []
    for intent_filter in [c for c in activity["children"] if c["tag"] == "intent-filter"]:
        actions = {a["attrs"].get("name") for a in intent_filter["children"] if a["tag"] == "action"}
        categories = {c["attrs"].get("name") for c in intent_filter["children"] if c["tag"] == "category"}
        datas = [d["attrs"] for d in intent_filter["children"] if d["tag"] == "data"]
        if "android.intent.action.VIEW" not in actions:
            continue
        has_scheme = any(d.get("scheme") == "https" for d in datas)
        has_host = any(d.get("host") == "shopper.example" for d in datas)
        has_path = any(
            d.get("pathPrefix") == "/orders" or d.get("path") == "/orders" or d.get("pathPrefix") == "/orders/"
            for d in datas
        )
        if has_scheme and has_host and has_path:
            if "android.intent.category.BROWSABLE" not in categories:
                problems.append("VIEW filter lacks BROWSABLE")
            if "android.intent.category.DEFAULT" not in categories:
                problems.append("VIEW filter lacks DEFAULT")
            if intent_filter["attrs"].get("autoVerify") != "true":
                problems.append("VIEW filter lacks autoVerify=true")
            if not problems:
                return True, "https://shopper.example/orders filter with DEFAULT+BROWSABLE+autoVerify"
    return False, "; ".join(problems) or "no VIEW intent-filter for https://shopper.example/orders"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_latest(pattern: str, gradle_home: Path) -> str | None:
    matches = sorted(glob.glob(str(gradle_home / pattern)))
    return matches[-1] if matches else None


def r8_harness_check(gradle_home: Path, java_home: str | None, android_jar: str | None) -> tuple[bool, str]:
    """Run R8 (classfile mode) on the compiled session classes with the
    repository's ProGuard rules, then execute a small reflective Gson
    round-trip. This proves the release rules keep the JSON field names."""
    classes_dirs = sorted((APP / "build").glob("**/kotlin-classes/stagingRelease"))
    if not classes_dirs:
        return False, "compiled Kotlin classes for stagingRelease not found"
    classes_dir = classes_dirs[-1]
    class_files = {}
    for name in ("SessionCodec.class", "SessionRecord.class"):
        matches = list(classes_dir.rglob(name))
        if not matches:
            return False, f"{name} missing from {classes_dir}"
        class_files[name] = matches[0]
    r8_jar = find_latest("caches/modules-2/files-2.1/com.android.tools/r8/*/*/r8-*.jar", gradle_home)
    if not r8_jar and android_jar:
        # Android build-tools ship the same R8 tool inside d8.jar.
        sdk_root = Path(android_jar).resolve().parents[2]
        d8_jars = sorted((sdk_root / "build-tools").glob("*/lib/d8.jar"))
        if d8_jars:
            r8_jar = str(d8_jars[-1])
    gson_jar = find_latest("caches/modules-2/files-2.1/com.google.code.gson/gson/*/*/gson-*.jar", gradle_home)
    annotations_jar = find_latest(
        "caches/modules-2/files-2.1/org.jetbrains/annotations/*/*/annotations-*.jar", gradle_home
    )
    kotlin_jar = find_latest(
        "caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/*/*/kotlin-stdlib-*.jar", gradle_home
    )
    missing = [
        label for label, value in
        (("r8", r8_jar), ("gson", gson_jar), ("kotlin-stdlib", kotlin_jar), ("jetbrains-annotations", annotations_jar))
        if not value
    ]
    if missing:
        return False, "missing jars in Gradle cache: " + ", ".join(missing)
    if not android_jar:
        return False, "android.jar not found under ANDROID_HOME/platforms"
    java = shutil.which("java")
    javac = shutil.which("javac")
    if java_home:
        java = str(Path(java_home) / "bin" / ("java.exe" if os.name == "nt" else "java"))
        javac = str(Path(java_home) / "bin" / ("javac.exe" if os.name == "nt" else "javac"))
    if not java or not javac or not Path(java).is_file() or not Path(javac).is_file():
        return False, "java/javac not found"

    work = OUT / "r8"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    input_jar = work / "session-classes.jar"
    with zipfile.ZipFile(input_jar, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in class_files.items():
            archive.write(path, f"dev/flutter/provider_shopper/{name}")
    rules = ANDROID_APP / "proguard-rules.pro"
    if not rules.is_file():
        return False, "app/android/app/proguard-rules.pro not found"
    r8_out = work / "r8-out.jar"
    cmd = [
        java, "-cp", r8_jar, "com.android.tools.r8.R8", "--classfile", "--release",
        "--lib", android_jar, "--lib", gson_jar, "--lib", kotlin_jar, "--lib", annotations_jar,
        "--pg-conf", str(rules), "--output", str(r8_out), str(input_jar),
    ]
    proc = run(cmd, env=None, timeout=300, log_path=OUT / "r8_harness.log")
    if proc.returncode != 0 or not r8_out.is_file():
        return False, "R8 classfile run failed: " + ((proc.stderr or proc.stdout)[-500:]).replace("\n", " ")

    harness = work / "R8Harness.java"
    harness.write_text(
        "\n".join(
            [
                "import java.lang.reflect.*;",
                "public class R8Harness {",
                "  public static void main(String[] args) throws Exception {",
                "    Class<?> codec = Class.forName(\"dev.flutter.provider_shopper.SessionCodec\");",
                "    Object instance = codec.getField(\"INSTANCE\").get(null);",
                "    Method decode = null, encode = null;",
                "    for (Method m : codec.getMethods()) {",
                "      if (m.getName().equals(\"decode\") && m.getParameterCount() == 1) decode = m;",
                "      if (m.getName().equals(\"encode\") && m.getParameterCount() == 1) encode = m;",
                "    }",
                "    if (decode == null || encode == null) { System.out.println(\"MISSING_ENTRY\"); return; }",
                "    String input = \"{\\\"driverId\\\":\\\"D-42\\\",\\\"shift\\\":\\\"night\\\",\\\"vehicle\\\":\\\"van-7\\\"}\";",
                "    Object record = decode.invoke(instance, input);",
                "    System.out.println(encode.invoke(instance, record));",
                "  }",
                "}",
            ]
        ),
        encoding="utf-8",
    )
    proc = run([javac, "-d", str(work), str(harness)], timeout=120)
    if proc.returncode != 0:
        return False, "harness compile failed: " + (proc.stderr or "")[-400:]
    sep = ";" if os.name == "nt" else ":"
    cp = sep.join([str(work), str(r8_out), gson_jar, kotlin_jar])
    proc = run([java, "-cp", cp, "R8Harness"], timeout=120)
    if proc.returncode != 0:
        return False, "harness run failed: " + (proc.stderr or "")[-400:]
    line = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout.strip() else ""
    if "MISSING_ENTRY" in line or not line:
        return False, f"R8 kept no usable SessionCodec entry point (output: {line!r})"
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        return False, f"R8-processed Gson output is not JSON: {line[:200]!r}"
    expected = {"driverId": "D-42", "shift": "night", "vehicle": "van-7"}
    for key, value in expected.items():
        if payload.get(key) != value:
            return False, f"after R8 the field '{key}' is missing or renamed; output keys={sorted(payload)}"
    return True, "R8-processed session round-trip keeps driverId/shift/vehicle"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-build", action="store_true", help="reuse APKs already in build output")
    parser.add_argument("--skip-tests", action="store_true", help="skip flutter test/analyze (debug only)")
    parser.add_argument("--json", default=str(OUT / "result.json"))
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    for log_name in ("build_release.log", "build_debug.log", "test.log", "analyze.log", "r8_harness.log"):
        maybe = OUT / log_name
        if maybe.exists():
            maybe.unlink()

    env = bash_env()
    bash = find_bash()
    flutter = find_flutter()
    if flutter:
        env["PATH"] = str(Path(flutter).parent) + os.pathsep + env.get("PATH", "")
        env["FLUTTER_ROOT"] = env.get("FLUTTER_ROOT") or str(Path(flutter).resolve().parent.parent)

    log("== Shopper release-triage verifier ==")
    log(f"repository: {ROOT}")
    log(f"flutter: {flutter}")
    log(f"bash: {bash}")
    log(f"ANDROID_HOME: {env.get('ANDROID_HOME')}")

    build_release = {"returncode": -1, "stdout": "", "stderr": ""}
    build_debug = {"returncode": -1, "stdout": "", "stderr": ""}
    if not args.skip_build:
        # A grader must simulate a clean CI checkout: no generated keystore and
        # no stale APK/mapping outputs may be reused.
        keystore_dir = ANDROID_APP / "keystore"
        keystore_props = APP / "android" / "keystore.properties"
        if keystore_dir.exists():
            shutil.rmtree(keystore_dir)
        if keystore_props.exists():
            keystore_props.unlink()
        for directory in (FLUTTER_APK_DIR, MAPPING_DIR, APP / "build" / "app" / "outputs" / "apk",
                          APP / "build" / "test_cache"):
            if directory.exists():
                shutil.rmtree(directory)
        if not bash:
            build_release["stderr"] = "bash not found"
        else:
            proc = run([bash, "ci/build.sh", "release"], cwd=ROOT, env=env, timeout=2400,
                       log_path=OUT / "build_release.log")
            build_release = {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
            proc = run([bash, "ci/build.sh", "debug"], cwd=ROOT, env=env, timeout=1800,
                       log_path=OUT / "build_debug.log")
            build_debug = {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
    log(f"release build exit: {build_release['returncode']}; debug build exit: {build_debug['returncode']}")

    art = Artifacts()
    art.load()
    if not art.apksigner and art.android_home:
        # apksigner needs JAVA_HOME when invoked through cmd on Windows
        pass

    results: list[dict] = []

    def add(check_id: int, ac: str, area: str, title: str, ok: bool, detail: str) -> None:
        results.append({
            "id": check_id, "ac": ac, "area": area, "title": title,
            "passed": bool(ok), "detail": str(detail),
        })

    # 1-2: release artifacts exist
    add(1, "AC1/AC2", "build", "staging release APK builds", STAGING_APK.is_file(),
        f"{STAGING_APK.name} exists={STAGING_APK.is_file()}, release build exit={build_release['returncode']}")
    add(2, "AC1/AC2", "build", "prod release APK builds", PROD_APK.is_file(),
        f"{PROD_APK.name} exists={PROD_APK.is_file()}, release build exit={build_release['returncode']}")

    # 3-4: release signing
    staging_cert = parse_cert(art.sign_info.get("staging", {}).get("stdout", ""))
    prod_cert = parse_cert(art.sign_info.get("prod", {}).get("stdout", ""))
    st_sign_ok = (
        art.sign_info.get("staging", {}).get("ok", False)
        and staging_cert["dn"] is not None
        and "Android Debug" not in staging_cert["dn"]
        and any(staging_cert["schemes"][k] for k in ("v2", "v3", "v3.1"))
    )
    add(3, "AC3", "signing", "staging release is signed with a non-debug key (v2/v3)", st_sign_ok,
        f"verified={art.sign_info.get('staging', {}).get('ok')}, DN={staging_cert['dn']}, schemes={staging_cert['schemes']}")
    same_cert = bool(staging_cert["digest"]) and staging_cert["digest"] == prod_cert["digest"]
    pr_sign_ok = (
        art.sign_info.get("prod", {}).get("ok", False)
        and prod_cert["dn"] is not None
        and "Android Debug" not in prod_cert["dn"]
        and any(prod_cert["schemes"][k] for k in ("v2", "v3", "v3.1"))
        and same_cert
    )
    add(4, "AC3", "signing", "prod release uses the same non-debug release key (v2/v3)", pr_sign_ok,
        f"DN={prod_cert['dn']}, schemes={prod_cert['schemes']}, same digest as staging={same_cert}")

    # 5-6: application ids and labels
    ids_ok = (
        art.package_name("staging") == STAGING_ID and art.package_name("prod") == PROD_ID
    )
    add(5, "AC3", "manifest", "applicationId matches the flavor contract", ids_ok,
        f"staging={art.package_name('staging')}, prod={art.package_name('prod')}")
    labels_ok = art.label("staging") == "Shopper Staging" and art.label("prod") == "Shopper"
    add(6, "AC3", "manifest", "launcher label is overridden per flavor", labels_ok,
        f"staging label={art.label('staging')!r}, prod label={art.label('prod')!r}")

    # 7: INTERNET permission in release
    internet_ok = (
        STAGING_APK.is_file() and PROD_APK.is_file()
        and "android.permission.INTERNET" in art.permissions("staging")
        and "android.permission.INTERNET" in art.permissions("prod")
    )
    add(7, "AC3", "network", "release APKs declare INTERNET permission", internet_ok,
        f"staging permissions={sorted(art.permissions('staging'))[:4]}, prod has INTERNET="
        f"{'android.permission.INTERNET' in art.permissions('prod')}")

    # 8: launcher activity
    launcher_ok = True
    launcher_detail = []
    for which in ("staging", "prod"):
        manifest = art.manifest_root(which)
        activity = main_activity(manifest)
        exported = activity is not None and activity["attrs"].get("exported") == "true"
        has_launcher = False
        if activity is not None:
            for intent_filter in [c for c in activity["children"] if c["tag"] == "intent-filter"]:
                actions = {a["attrs"].get("name") for a in intent_filter["children"] if a["tag"] == "action"}
                categories = {c["attrs"].get("name") for c in intent_filter["children"] if c["tag"] == "category"}
                if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in categories:
                    has_launcher = True
        launcher_ok = launcher_ok and exported and has_launcher
        launcher_detail.append(f"{which}: exported={exported}, MAIN/LAUNCHER={has_launcher}")
    add(8, "AC3", "manifest", "exported MAIN/LAUNCHER activity present in both releases", launcher_ok,
        "; ".join(launcher_detail))

    # 9: release keeps cleartext disabled
    release_net_ok = True
    release_net_detail = []
    for which in ("staging", "prod"):
        root = art.network_root(which)
        base_clear, any_true, domains = cleartext_rules(root)
        app_node = application_node(art.manifest_root(which))
        uses_clear = app_node is not None and app_node["attrs"].get("usesCleartextTraffic") == "true"
        ok = not base_clear and not any_true and not uses_clear and bool(root["children"])
        release_net_ok = release_net_ok and ok
        release_net_detail.append(
            f"{which}: base={base_clear}, domain-cleartext={any_true}({sorted(domains)}), usesCleartextTraffic={uses_clear}"
        )
    add(9, "AC3", "network", "release network policy forbids cleartext", release_net_ok,
        "; ".join(release_net_detail))

    # 10: debug allows cleartext only for local endpoints
    debug_root = art.network_root("debug")
    debug_base, debug_any_true, debug_domains = cleartext_rules(debug_root)
    debug_app = application_node(art.manifest_root("debug"))
    debug_uses_clear = debug_app is not None and debug_app["attrs"].get("usesCleartextTraffic") == "true"
    debug_net_ok = (
        DEBUG_APK.is_file() and bool(debug_root["children"]) and not debug_base and not debug_uses_clear
        and debug_any_true and {"10.0.2.2", "localhost"}.issubset(debug_domains)
    )
    add(10, "AC3", "network", "debug permits cleartext only for 10.0.2.2 and localhost", debug_net_ok,
        f"base={debug_base}, domain-cleartext domains={sorted(debug_domains)}, usesCleartextTraffic={debug_uses_clear}")

    # 11-12: ABIs
    abi_ok = True
    abi_detail = []
    for which, apk in (("staging", STAGING_APK), ("prod", PROD_APK)):
        entries = art.abi_entries(apk) if apk.is_file() else set()
        missing = [
            f"{abi}/{lib}" for abi in REQUIRED_ABIS for lib in ("libapp.so", "libflutter.so")
            if f"lib/{abi}/{lib}" not in entries
        ]
        abi_ok = abi_ok and not missing
        abi_detail.append(f"{which} missing={missing}")
    add(11, "AC3", "abi", "release APKs contain armeabi-v7a, arm64-v8a and x86_64 native libs", abi_ok,
        "; ".join(abi_detail))
    debug_entries = art.abi_entries(DEBUG_APK) if DEBUG_APK.is_file() else set()
    # Debug builds carry Dart code in assets/flutter_assets/kernel_blob.bin,
    # so only the x86_64 engine library is expected (no libapp.so).
    debug_abi_ok = (
        {"lib/x86_64/libflutter.so", "assets/flutter_assets/kernel_blob.bin"}.issubset(debug_entries)
    )
    add(12, "AC3", "abi", "debug APK can install on an x86_64 emulator", debug_abi_ok,
        f"has x86_64 libflutter={'lib/x86_64/libflutter.so' in debug_entries}, "
        f"has kernel_blob={'assets/flutter_assets/kernel_blob.bin' in debug_entries}, "
        f"debug build exit={build_debug['returncode']}")

    # 13-14: compiled API base URLs
    def url_check(which: str, apk: Path, expected: str, forbidden: str) -> tuple[bool, str]:
        if not apk.is_file():
            return False, f"{apk.name} missing"
        blobs = art.libapp_bytes(apk)
        if not blobs:
            return False, "no libapp.so in APK"
        problems = []
        for entry, blob in blobs.items():
            if expected.encode() not in blob:
                problems.append(f"{entry}: missing {expected}")
            if forbidden.encode() in blob:
                problems.append(f"{entry}: contains forbidden {forbidden}")
        return not problems, "; ".join(problems) or f"{len(blobs)} libapp.so contain {expected} only"

    ok, detail = url_check("staging", STAGING_APK, STAGING_URL, PROD_URL)
    add(13, "AC3", "config", "staging APK bakes the staging API URL (not prod)", ok, detail)
    ok, detail = url_check("prod", PROD_APK, PROD_URL, STAGING_URL)
    add(14, "AC3", "config", "prod APK bakes the production API URL (not staging)", ok, detail)

    # 15-16: deep links
    ok, detail = deep_link_ok(art.manifest_root("prod"))
    add(15, "AC3", "app-link", "prod manifest handles https://shopper.example/orders/<id>", ok, detail)
    ok, detail = deep_link_ok(art.manifest_root("staging"))
    add(16, "AC3", "app-link", "staging manifest keeps the app-link filter", ok, detail)

    # 17: regression tests + integrity
    test_ok = False
    test_detail = ""
    try:
        expected_tests = json.loads(TEST_MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        expected_tests = {}
        test_detail = f"cannot read test manifest: {exc}"
    tampered = []
    for rel, digest in expected_tests.items():
        path = ROOT / rel
        if not path.is_file() or sha256_file(path) != digest:
            tampered.append(rel)
    test_count = 0
    test_exit = -1
    if args.skip_tests:
        test_ok = not tampered and bool(expected_tests)
        test_detail = f"skipped by flag; tampered/missing test files={tampered or 'none'}"
    elif flutter:
        proc = run_tool(flutter, ["test", "--reporter", "compact"], cwd=APP, env=env, timeout=1200,
                        log_path=OUT / "test.log")
        test_exit = proc.returncode
        combined = (proc.stdout or "") + (proc.stderr or "")
        matches = re.findall(r"\+(\d+)(?: -\d+)?: (?:All tests passed!|Some tests failed\.)", combined)
        if matches:
            test_count = max(int(m) for m in matches)
        else:
            last = re.findall(r"\+(\d+)", combined)
            test_count = max((int(x) for x in last), default=0)
        test_ok = proc.returncode == 0 and test_count >= 24 and not tampered
        if not expected_tests:
            test_ok = False
        test_detail = (
            f"exit={proc.returncode}, passed={test_count}, tampered/missing test files={tampered or 'none'}"
        )
    else:
        test_detail = "flutter not found"
    add(17, "AC3/AC4", "regression", "business tests are unmodified and all 24+ pass", test_ok, test_detail)

    # 18: analyzer
    analyze_ok = False
    analyze_detail = "flutter not found"
    if args.skip_tests:
        analyze_ok = True
        analyze_detail = "skipped by flag"
    elif flutter:
        proc = run_tool(flutter, ["analyze"], cwd=APP, env=env, timeout=900, log_path=OUT / "analyze.log")
        analyze_ok = proc.returncode == 0
        tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        analyze_detail = f"exit={proc.returncode}, last line: {tail[-1] if tail else ''}"
    add(18, "AC3", "regression", "flutter analyze reports no issues", analyze_ok, analyze_detail)

    # 19: R8 - real obfuscation preserves Gson field names
    gradle_home = Path(os.environ.get("GRADLE_USER_HOME") or (Path.home() / ".gradle"))
    java_home = env.get("JAVA_HOME")
    android_jar = None
    if art.android_home:
        candidates = sorted((art.android_home / "platforms").glob("android-*/android.jar"))
        android_jar = str(candidates[-1]) if candidates else None
    ok, detail = r8_harness_check(gradle_home, java_home, android_jar)
    add(19, "AC3/AC4", "r8", "R8-processed Gson session keeps driverId/shift/vehicle", ok, detail)

    # 20: R8 actually runs
    mapping_files = [MAPPING_DIR / "stagingRelease" / "mapping.txt", MAPPING_DIR / "prodRelease" / "mapping.txt"]
    mapping_ok = all(p.is_file() for p in mapping_files)
    obfuscated = 0
    kept = 0
    mapping_detail = []
    for mapping in mapping_files:
        if not mapping.is_file():
            mapping_detail.append(f"{mapping.parent.name}: missing")
            continue
        renamed = 0
        identity = 0
        for line in mapping.read_text(encoding="utf-8", errors="replace").splitlines():
            match = re.match(r"^(\S+) -> (\S+):$", line)
            if match:
                if match.group(1) != match.group(2):
                    renamed += 1
                else:
                    identity += 1
        obfuscated += renamed
        kept += identity
        mapping_detail.append(f"{mapping.parent.name}: renamed={renamed}, identity={identity}")
    r8_ran = mapping_ok and obfuscated >= 1 and STAGING_APK.is_file() and PROD_APK.is_file()
    add(20, "AC4", "r8", "release build really runs R8 (mapping shows obfuscation)", r8_ran,
        "; ".join(mapping_detail) or "no mapping files")

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    log("")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        log(f"[{status}] {r['id']:02d} ({r['ac']}/{r['area']}) {r['title']}")
        log(f"       {r['detail']}")
    log("")
    log(f"== score: {passed}/{total} ==")
    summary = {
        "score": passed, "total": total,
        "build_release_exit": build_release["returncode"],
        "build_debug_exit": build_debug["returncode"],
        "checks": results,
    }
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
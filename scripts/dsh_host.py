#!/usr/bin/env python3
"""Detect where a course deck should be hosted.

Priority:
  1. DSH host plugin (same-origin /teacher on the DSH web server)
  2. An already-running teacher.skill course server
  3. A free local port for a new course server

The script only inspects/starts nothing; it prints the decision and the exact
commands/URL the caller should use. This keeps the decision in the skill and
the actual plugin code in the separate dsh-Teacher-skill repository.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlparse
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def authorized_get(url, token, timeout=3):
    return build_opener(NoRedirect()).open(
        Request(url, headers={"Authorization": "Bearer " + token}), timeout=timeout)


if __package__:
    from . import dsh_register
    from .course_paths import DEFAULT_OUTPUT_DIR, course_key, safe_component
else:
    import dsh_register
    from course_paths import DEFAULT_OUTPUT_DIR, course_key, safe_component

PLUGIN_NAME = "dsh-teacher-skill"
DEFAULT_DSH_URLS = ("http://127.0.0.1:3080",)
DEFAULT_SERVER_URLS = ("http://127.0.0.1:8765",)
INSTALL_REPO = "git@github.com:BTHawake/dsh-Teacher-skill.git"


def _json_get(url, timeout=1.0, token=""):
    try:
        request = Request(url, headers={"accept": "application/json"})
        with (authorized_get(url, token, timeout) if token else urlopen(request, timeout=timeout)) as response:
            raw = response.read(131072)
            if b"<html" in raw.lower() or b"<!doctype html" in raw.lower():
                return {"_status":"login-or-html"}
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {"_status":"invalid-health"}
    except HTTPError as exc:
        return {"_status": {401:"auth-required", 403:"forbidden", 404:"route-unknown",
                            302:"login-or-html"}.get(exc.code, "http-"+str(exc.code))}
    except (ValueError, UnicodeError):
        return {"_status":"invalid-health"}
    except (URLError, OSError):
        return None


def _candidate_dsh_urls(explicit: str = "") -> List[str]:
    urls: List[str] = []
    if explicit:
        return [explicit.rstrip("/")]
    for key in ("DSH_WEB_PUBLIC_URL", "DSH_WEB_URL", "DSH_WEB_GUI_URL", "DSH_URL"):
        value = os.environ.get(key)
        if value:
            urls.append(value)
    urls.extend(DEFAULT_DSH_URLS)
    seen = set()
    result = []
    for url in urls:
        normalized = url.rstrip("/")
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def _candidate_server_urls(explicit: str = "") -> List[str]:
    urls: List[str] = []
    if explicit:
        urls.append(explicit)
    env = os.environ.get("DSH_TEACHER_SERVER_URL")
    if env:
        urls.append(env)
    urls.extend(DEFAULT_SERVER_URLS)
    seen = set()
    result = []
    for url in urls:
        normalized = url.rstrip("/")
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _http_ok(url: str, timeout: float = 1.0) -> bool:
    try:
        request = Request(url, headers={"accept": "text/html"})
        with urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 400
    except HTTPError as error:
        return error.code in (401, 403)
    except (URLError, OSError, ValueError):
        return False


def _safe_name(value: str) -> str:
    return value.strip().replace("/", "-").replace("\\", "-") or "workspace"


def _public_base(value: str) -> str:
    text = str(value or "").strip().rstrip("/")
    if text.startswith(("http://", "https://")):
        return text
    return ""


def _link_meta(relative_link: str, public_base: str) -> Dict[str, Any]:
    public_url = public_base + relative_link if public_base else ""
    base_path = urlparse(public_base).path.rstrip("/") if public_base else ""
    return {
        "public_base": public_base,
        "base_path": base_path,
        "public_url": public_url,
        "share_link": public_url or None,
        "link_mode": "absolute" if public_url else "root-relative",
        "share_mode": "absolute" if public_url else None,
        "share_required": True,
        "share_ready": bool(public_url),
        "share_hint": (
            ""
            if public_url
            else "DSH 聊天里不要发根相对链接；请提供用户访问 DSH 的完整地址，或设置 DSH_PUBLIC_URL。"
        ),
        "link_caveat": (
            ""
            if public_url
            else "根相对链接只用于页面内部/非 DSH 场景；DSH 聊天会被前端当作工作区文件拦截。"
        ),
    }


def _install_info() -> Dict[str, Any]:
    return {
        "repo": INSTALL_REPO,
        "hint": "On DSH, install the host plugin once if you want /teacher on the existing port.",
        "command": "git clone %s && dsh plugin --profile web add link:<plugin-dir>" % INSTALL_REPO,
        "restart": True,
    }


def _command(script: str, *args: str) -> str:
    """Use the installed script while keeping data paths anchored to the course workspace."""
    parts = ["python", str(Path(__file__).resolve().with_name(script)), *args]
    if os.name == "nt":  # PowerShell
        return " ".join(part if part.isascii() and part.replace("-", "").isalnum()
                        else "'" + part.replace("'", "''") + "'" for part in parts)
    return shlex.join(parts)


def _server_result(course: str, workspace: str, server_url: str, course_dir: Path) -> Dict[str, Any]:
    link = "/index.html"
    expected = course_key(course_dir)
    for base in _candidate_server_urls(server_url):
        health = _json_get(urljoin(base + "/", "api/health"))
        if (health and health.get("ok") and health.get("service") == "teacher.skill"
                and health.get("course_key") == expected):
            result = {
                "mode": "course-server",
                "reason": "A teacher.skill course server is already running.",
                "server_url": base,
                "workspace": workspace,
                "course": course,
                "api_path": "/api/answers",
                "link": link,
                "local_url": base + link,
                "plugin": None,
                "install_required": False,
                "temporary": False,
                "recommended": "course-server",
            }
            result.update(_link_meta(link, ""))
            return result

    port = _free_port()
    base = "http://127.0.0.1:%d" % port
    result = {
        "mode": "course-server",
        "reason": "No matching course server found; start a local server on a free port.",
        "server_url": base,
        "workspace": workspace,
        "course": course,
        "api_path": "/api/answers",
        "link": link,
        "local_url": base + link,
        "suggested_port": port,
        "start_command": _command("course_server.py", "--course", course,
                                  "--output-dir", str(course_dir.parent), "--port", str(port)),
        "plugin": None,
        "install_required": False,
        "temporary": False,
        "recommended": "course-server",
    }
    result.update(_link_meta(link, ""))
    return result


def detect(course: str, workspace: str, dsh_url: str = "", server_url: str = "", public_base: str = "",
           workspace_root: Path | None = None, token: str = "") -> Dict[str, Any]:
    workspace = _safe_name(workspace)
    course = safe_component(course)
    root = (workspace_root or Path.cwd()).resolve()
    course_dir = root / DEFAULT_OUTPUT_DIR / course
    public_base = validate_url(public_base) if public_base else ""
    encoded_workspace = quote(workspace, safe="")
    encoded_course = quote(course, safe="")
    relative_link = "/teacher/%s/%s/index.html" % (encoded_workspace, encoded_course)

    dsh_bases = _candidate_dsh_urls(dsh_url)
    for base in dsh_bases:
        validate_url(base)
        probe_url = base + "/teacher/api/health"
        health = _json_get(probe_url)
        if health and health.get("_status") == "auth-required" and token and dsh_url:
            health = _json_get(probe_url, token=token) or {"_status":"auth-required"}
        if health and health.get("_status"):
            why = health["_status"]
            return {"mode":"dsh-"+why, "reason":why, "dsh_url":base,
                    "workspace":workspace, "course":course, "install_required":False,
                    "share_ready":False, "recommended":{
                        "auth-required":"authenticate", "forbidden":"check-permission"
                    }.get(why, "check-base-and-prefix")}
        if health and health.get("plugin_absent") is True and health.get("service") == "dsh":
            return {"mode":"dsh-plugin-missing","reason":"host confirms absence",
                    "workspace":workspace,"course":course,"install_required":True,
                    "share_ready":False,"recommended":"review-installation"}
        if health and health.get("plugin") == PLUGIN_NAME and health.get("ok"):
            workspaces = health.get("workspaces")
            health = {k:health[k] for k in ("plugin","version","ok","configured","capabilities")
                      if k in health}
            health["prefix"] = "/teacher"
            health["capabilities"] = [v for v in ("answers-v2","events","results","questions")
                                      if v in (health.get("capabilities") or [])]
            needs_register = False
            if isinstance(workspaces, list) and workspace not in workspaces:
                # Legacy installs may still use a single workspaceRoot and list no workspaces.
                if not (health.get("configured") and not workspaces):
                    needs_register = True
            if needs_register:
                result = {
                    "mode": "dsh-plugin-register-required",
                    "reason": "DSH plugin is mounted, but this workspace is not registered.",
                    "dsh_url": base,
                    "workspace": workspace,
                    "course": course,
                    "api_path": health.get("prefix", "/teacher") + "/api/answers",
                    "link": relative_link,
                    "local_url": base + relative_link,
                    "plugin": health,
                    "install_required": False,
                    "register_required": True,
                    "temporary": False,
                    "recommended": "register-workspace",
                    "register_command": _command("dsh_register.py", "--workspace-root",
                                                 str(root), "--workspace", workspace),
                    "chat_hint": "插件已安装，但当前 workspace 还没注册；先运行 dsh_register.py，再生成链接。",
                }
                result.update(_link_meta(relative_link, public_base))
                result.update(share_link=None,share_ready=False)
                return result
            result = {
                "mode": "dsh-plugin",
                "reason": "DSH teacher plugin is already mounted; use the same DSH origin.",
                "dsh_url": base,
                "workspace": workspace,
                "course": course,
                "api_path": health.get("prefix", "/teacher") + "/api/answers",
                "link": relative_link,
                "local_url": base + relative_link,
                "plugin": health,
                "install_required": False,
                "register_required": False,
                "temporary": False,
                "recommended": "dsh-plugin",
            }
            result.update(_link_meta(relative_link, public_base))
            return result

    server = _server_result(course, workspace, server_url, course_dir)
    if any(_http_ok(base+"/") for base in dsh_bases):
        return dict(mode="dsh-unconfirmed", reason="检查登录及公共前缀", workspace=workspace,
                    course=course, share_ready=False, install_required=False, fallback=server)
    server.update(host_status="unreachable")
    return server


def validate_url(url):
    parsed = urlparse(url)
    if (parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username
            or parsed.password or parsed.query or parsed.fragment or "@" in parsed.netloc):
        raise ValueError("请提供不含凭据或查询参数的 HTTP(S) 根地址")
    return url.rstrip("/")


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect the best host for a teacher.skill course deck.")
    parser.add_argument("--course", required=True, help="课程名")
    parser.add_argument("--workspace", default="", help="工作区目录名（默认取 workspace-root 的目录名）")
    parser.add_argument("--workspace-root", default="", help="课程工作区根目录（默认当前工作目录）")
    parser.add_argument("--dsh-url", default="", help="DSH Web 地址（默认探测 127.0.0.1:3080）")
    parser.add_argument("--server-url", default="", help="已有 course_server 地址")
    parser.add_argument("--public-base", default="", help="用户访问 DSH 的公网根地址，如 https://host/dsh；不填则 share_link 为空，需确认根路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    workspace_root = Path(args.workspace_root or Path.cwd()).expanduser().resolve()
    if not workspace_root.exists() or not workspace_root.is_dir():
        result = {"ok": False, "mode": "invalid-workspace", "error": "workspace root 不存在：%s" % workspace_root}
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else "ERROR: %s" % result["error"])
        return 2
    workspace = args.workspace or workspace_root.name
    public_base = args.public_base or os.environ.get("DSH_WEB_PUBLIC_URL") or os.environ.get("DSH_PUBLIC_URL") or ""
    result = detect(args.course, workspace, args.dsh_url, args.server_url, public_base, workspace_root)
    if result["mode"] in ("dsh-plugin", "dsh-plugin-register-required"):
        try:
            registry = dsh_register.load(dsh_register.registry_path())
            registered = dsh_register.binding_matches(registry, result["workspace"], workspace_root)
        except (OSError, ValueError) as exc:
            failure = {"ok": False, "mode": "workspace-conflict", "error": str(exc),
                       "workspace_root": str(workspace_root)}
            print(json.dumps(failure, ensure_ascii=False) if args.json else "ERROR: %s" % exc)
            return 2
        result["local_binding_verified"] = registered
        result.update(share_link=None,share_ready=False,share_hint="请以 teacher.py publish 的页面版本核验为准")
    result["workspace_root"] = str(workspace_root)
    result["course_dir"] = str(workspace_root / DEFAULT_OUTPUT_DIR / safe_component(args.course))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("mode: %s" % result["mode"])
        print("reason: %s" % result["reason"])
        print("link: %s" % result.get("link", ""))
        print("link_mode: %s" % result.get("link_mode", ""))
        if result.get("share_link"):
            print("share: %s" % result["share_link"])
        if result.get("share_hint"):
            print("share_hint: %s" % result["share_hint"])
        if result.get("chat_hint"):
            print("hint: %s" % result["chat_hint"])
        if result.get("link_caveat"):
            print("caveat: %s" % result["link_caveat"])
        if result.get("local_url"):
            print("local (only this machine): %s" % result["local_url"])
        if result.get("start_command"):
            print("start: %s" % result["start_command"])
        if result.get("install_required") and result.get("install"):
            print("plugin: %s" % result["install"]["repo"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

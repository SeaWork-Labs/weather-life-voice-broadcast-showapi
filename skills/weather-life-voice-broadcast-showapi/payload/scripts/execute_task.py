#!/usr/bin/env python3
"""
天气生活语音播报 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --city "城市名称" [--date "YYYY-MM-DD"] [--async]

功能：异步提交天气播报任务。系统自动完成城市消歧、日期补全、精准天气查询、
温馨播报文案生成、glm-tts语音合成与动画风格1:1配图生成，仅返回唯一 task_id。

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import datetime
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    city: str,
    date: str = "",
    mode: str = "async"
) -> dict:
    """
    执行天气生活语音播报生成任务

    Args:
        city: 要查询天气的城市名称（必填），系统会自动进行地名消歧以确保准确性
        date: 要查询天气的日期（格式：YYYY-MM-DD），不填则默认获取当天日期
        mode: 调用模式，async（异步，推荐）或 sync（同步）

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的响应，
              异步模式下 showapi_res_body 中含唯一 task_id
    """
    # 0. 入参校验与清洗
    city = (city or "").strip()
    if not city:
        raise ValueError("city 不能为空，请提供要查询天气的城市名称。")

    date = (date or "").strip()
    if date:
        try:
            datetime.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("date 格式错误，应为 YYYY-MM-DD，例如 2026-09-23。")

    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 构建请求
    url = "https://route.showapi.com/flow/execute/6a855d423c51f2e31100cf3b"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体（date 为可选参数，未填写时不传，服务端默认取当天日期）
    payload = {
        "city": city
    }
    if date:
        payload["date"] = date

    # 3. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 4. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 5. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="天气生活语音播报 - 执行任务")
    parser.add_argument("--city", "-c", required=True, help="要查询天气的城市名称（必填），如：潢川")
    parser.add_argument("--date", "-d", default="", help="查询日期（YYYY-MM-DD），不填默认当天")
    parser.add_argument("--async", dest="mode", action="store_const", const="async", default="sync", help="使用异步模式")

    args = parser.parse_args()

    result = execute_task(
        city=args.city,
        date=args.date,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
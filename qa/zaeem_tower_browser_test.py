#!/usr/bin/env python3
"""Browser QA for the published ZAEEM TOWER GLB viewer.

Example:
  python qa/zaeem_tower_browser_test.py
  python qa/zaeem_tower_browser_test.py --base-url http://127.0.0.1:8766/zaeem-tower/
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import struct
import sys
from pathlib import Path

from playwright.async_api import async_playwright

VIEWPORTS = (
    ("desktop", 1440, 900),
    ("ipad", 768, 1024),
    ("mobile", 390, 844),
)
DEFAULT_URL = "https://ahnafalzaeem2k13.github.io/universal-workspace/zaeem-tower/"


def inspect_glb(data: bytes) -> dict:
    """Read the GLB v2 JSON chunk and report structural counts."""
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("Response is not a valid GLB file")
    version, declared_length = struct.unpack_from("<II", data, 4)
    if version != 2:
        raise ValueError(f"Expected GLB v2, got version {version}")
    if declared_length > len(data):
        raise ValueError(
            f"GLB declares {declared_length} bytes but only {len(data)} arrived"
        )
    json_length, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ValueError("First GLB chunk is not the JSON chunk")
    document = json.loads(data[20 : 20 + json_length].decode("utf-8").rstrip("\x00 "))
    return {
        "bytes": len(data),
        "version": version,
        "meshes": len(document.get("meshes", [])),
        "nodes": len(document.get("nodes", [])),
        "materials": len(document.get("materials", [])),
        "scenes": len(document.get("scenes", [])),
    }


async def run(base_url: str, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    report = {"url": base_url, "viewports": [], "passed": True}

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--enable-webgl",
                "--use-gl=swiftshader",
                "--enable-unsafe-swiftshader",
            ],
        )
        for name, width, height in VIEWPORTS:
            page = await browser.new_page(
                viewport={"width": width, "height": height},
                device_scale_factor=1,
            )
            errors: list[str] = []
            failed_requests: list[dict] = []
            glb_responses = []

            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda message: errors.append(message.text)
                if message.type == "error"
                else None,
            )
            page.on(
                "requestfailed",
                lambda request: failed_requests.append(
                    {"url": request.url, "failure": request.failure}
                ),
            )
            page.on(
                "response",
                lambda response: glb_responses.append(response)
                if response.url.lower().endswith(".glb")
                else None,
            )

            item = {
                "viewport": name,
                "size": [width, height],
                "errors": errors,
                "failed_requests": failed_requests,
                "checks": {},
            }
            try:
                response = await page.goto(
                    base_url, wait_until="networkidle", timeout=120_000
                )
                item["http_status"] = response.status if response else None
                try:
                    await page.locator("#loading").wait_for(
                        state="hidden", timeout=60_000
                    )
                    item["checks"]["loading_overlay_hidden"] = True
                except Exception as error:
                    item["checks"]["loading_overlay_hidden"] = False
                    item["loading_wait_error"] = str(error)

                await page.wait_for_timeout(1200)
                item["checks"]["main_page_http_200"] = bool(
                    response and response.status == 200
                )

                if glb_responses:
                    glb_response = glb_responses[0]
                    glb_bytes = await glb_response.body()
                    item["glb_http_status"] = glb_response.status
                    item["glb"] = inspect_glb(glb_bytes)
                    item["checks"]["glb_http_200"] = glb_response.status == 200
                    item["checks"]["glb_has_meshes"] = item["glb"]["meshes"] > 0
                else:
                    item["checks"]["glb_http_200"] = False
                    item["checks"]["glb_has_meshes"] = False

                page_info = await page.evaluate(
                    """() => {
                      const canvas = document.querySelector('canvas');
                      const box = canvas?.getBoundingClientRect();
                      return {
                        title: document.title,
                        canvasVisible: !!canvas && !!box && box.width > 0 && box.height > 0,
                        canvas: box ? {width: box.width, height: box.height} : null,
                        loadingDisplay: getComputedStyle(document.querySelector('#loading')).display,
                        scrollWidth: document.documentElement.scrollWidth,
                        viewportWidth: innerWidth,
                        runtime: window.__TOWER_QA__ || null
                      };
                    }"""
                )
                item["page"] = page_info
                item["checks"]["canvas_visible"] = page_info["canvasVisible"]
                item["checks"]["no_horizontal_overflow"] = (
                    page_info["scrollWidth"] <= page_info["viewportWidth"]
                )
                runtime = page_info.get("runtime") or {}
                item["checks"]["model_loaded_in_scene"] = bool(
                    runtime.get("loaded") and runtime.get("meshCount", 0) > 0
                )
                item["checks"]["model_bounds_valid"] = bool(
                    runtime.get("size")
                    and runtime["size"].get("y", 0) > 100
                    and runtime["size"].get("x", 0) > 20
                )
                item["model_runtime"] = runtime

                screenshot = output_dir / f"{name}.png"
                await page.screenshot(path=str(screenshot), full_page=True)
                item["screenshot"] = str(screenshot)

                # Use real pointer input, but avoid locator.click's navigation
                # wait on this continuously-rendering static Three.js page.
                reset_button = page.locator("#reset")
                spin_button = page.locator("#spin")
                reset_box = await reset_button.bounding_box()
                spin_box = await spin_button.bounding_box()
                await page.mouse.click(
                    reset_box["x"] + reset_box["width"] / 2,
                    reset_box["y"] + reset_box["height"] / 2,
                )
                await page.mouse.click(
                    spin_box["x"] + spin_box["width"] / 2,
                    spin_box["y"] + spin_box["height"] / 2,
                )
                started = await spin_button.get_attribute("aria-pressed")
                await page.mouse.click(
                    spin_box["x"] + spin_box["width"] / 2,
                    spin_box["y"] + spin_box["height"] / 2,
                )
                stopped = await spin_button.get_attribute("aria-pressed")
                item["checks"]["controls_clickable"] = (
                    bool(reset_box and spin_box)
                    and started == "true"
                    and stopped == "false"
                )
            except Exception as error:
                item["exception"] = repr(error)
                item["checks"]["controls_clickable"] = False

            item["errors"] = errors
            item["failed_requests"] = failed_requests
            item["checks"]["no_browser_errors"] = not errors
            item["checks"]["no_failed_requests"] = not failed_requests
            item["passed"] = all(item["checks"].values())
            report["passed"] = report["passed"] and item["passed"]
            report["viewports"].append(item)
            await page.close()

        await browser.close()

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default=os.environ.get("ZAEEM_TOWER_URL", DEFAULT_URL),
        help="Local or deployed ZAEEM TOWER viewer URL",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("/tmp/zaeem-tower-browser-review"),
        help="Directory for desktop, iPad, and mobile screenshots",
    )
    args = parser.parse_args()
    result = asyncio.run(run(args.base_url, args.output))
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

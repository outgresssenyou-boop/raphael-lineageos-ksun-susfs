#!/usr/bin/env python3
"""Unpack an official LineageOS boot.img, swap only the kernel image, repack, and verify."""

import argparse
import filecmp
import os
import shlex
import shutil
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Repack LineageOS boot.img with custom kernel Image.gz")
    parser.add_argument("--mkbootimg-dir", required=True, help="Path to android_system_tools_mkbootimg repo")
    parser.add_argument("--stock-boot", required=True, help="Path to official LineageOS boot.img")
    parser.add_argument("--kernel-image", required=True, help="Path to built arch/arm64/boot/Image.gz")
    parser.add_argument("--output", required=True, help="Path to output patched boot.img")
    parser.add_argument("--workdir", required=True, help="Working directory for unpack/verify")
    args = parser.parse_args()

    unpack_py = os.path.join(args.mkbootimg_dir, "unpack_bootimg.py")
    mkboot_py = os.path.join(args.mkbootimg_dir, "mkbootimg.py")

    unpacked_dir = os.path.join(args.workdir, "stock_unpacked")
    verify_dir = os.path.join(args.workdir, "repacked_verify")
    shutil.rmtree(unpacked_dir, ignore_errors=True)
    shutil.rmtree(verify_dir, ignore_errors=True)
    os.makedirs(unpacked_dir, exist_ok=True)
    os.makedirs(verify_dir, exist_ok=True)

    print(f"[+] Unpacking {args.stock_boot}...")
    res = subprocess.run(
        [sys.executable, unpack_py, "--boot_img", args.stock_boot, "--out", unpacked_dir, "--format=mkbootimg"],
        check=True,
        capture_output=True,
        text=True,
    )
    mk_args = shlex.split(res.stdout.strip())
    print(f"[+] Extracted mkbootimg args: {res.stdout.strip()}")

    # Swap only --kernel value while preserving every other official header/ramdisk/dtb/cmdline flag
    replaced = False
    new_args = []
    i = 0
    while i < len(mk_args):
        if mk_args[i] == "--kernel" and i + 1 < len(mk_args):
            new_args.extend(["--kernel", args.kernel_image])
            replaced = True
            i += 2
        else:
            new_args.append(mk_args[i])
            i += 1
    if not replaced:
        raise RuntimeError("Could not find --kernel in unpack_bootimg.py output")

    cmd = [sys.executable, mkboot_py, *new_args, "--output", args.output]
    print(f"[+] Repacking -> {args.output}...")
    subprocess.run(cmd, check=True)

    print("[+] Verifying repacked boot.img parity against stock boot.img...")
    verify_res = subprocess.run(
        [sys.executable, unpack_py, "--boot_img", args.output, "--out", verify_dir, "--format=mkbootimg"],
        check=True,
        capture_output=True,
        text=True,
    )
    print(f"[+] Repacked mkbootimg args: {verify_res.stdout.strip()}")

    for part in ("ramdisk", "dtb"):
        src_part = os.path.join(unpacked_dir, part)
        dst_part = os.path.join(verify_dir, part)
        if os.path.exists(src_part):
            if not filecmp.cmp(src_part, dst_part, shallow=False):
                raise RuntimeError(f"Parity check FAILED: {part} differs from stock!")
            print(f"    -> {part}: IDENTICAL")

    if not filecmp.cmp(args.kernel_image, os.path.join(verify_dir, "kernel"), shallow=False):
        raise RuntimeError("Parity check FAILED: kernel Image.gz differs!")
    print("    -> kernel Image.gz: IDENTICAL")

    size_mb = os.path.getsize(args.output) / (1024 * 1024)
    print(f"[+] Repack verified cleanly ({size_mb:.1f} MiB).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

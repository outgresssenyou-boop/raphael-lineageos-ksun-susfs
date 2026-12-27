#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KERNEL_DIR="${1:?Usage: $0 <kernel_dir> [ksun_repo] [ksun_branch] [ksun_ref]}"
KSUN_REPO="${2:-https://github.com/hestudio-community/KernelSU-Next.git}"
KSUN_BRANCH="${3:-legacy}"
KSUN_REF="${4:-1e19a8dbf5ac59f731113f1a5673f36808bf532f}"

cd "$KERNEL_DIR"

echo "[+] Cloning KernelSU-Next (full history + tags for accurate KSU_VERSION)..."
rm -rf KernelSU-Next
git clone -b "$KSUN_BRANCH" "$KSUN_REPO" KernelSU-Next
git -C KernelSU-Next fetch --tags --force
if [ -n "$KSUN_REF" ] && [ "$KSUN_REF" != "$KSUN_BRANCH" ]; then
  git -C KernelSU-Next checkout "$KSUN_REF"
fi

KSU_COMMIT_COUNT="$(git -C KernelSU-Next rev-list --count HEAD)"
KSU_VERSION="$((30000 + KSU_COMMIT_COUNT + 289))"
KSU_TAG="$(git -C KernelSU-Next describe --abbrev=0 --tags 2>/dev/null || echo 'v3.4.0-legacy')"
echo "[+] KernelSU-Next: commit=$(git -C KernelSU-Next rev-parse --short HEAD) count=${KSU_COMMIT_COUNT} version=${KSU_VERSION} tag=${KSU_TAG}"

echo "[+] Wiring drivers/kernelsu..."
ln -sfn "../KernelSU-Next/kernel" drivers/kernelsu
grep -q 'drivers/kernelsu/Kconfig' drivers/Kconfig || \
  sed -i '/^endmenu$/i source "drivers/kernelsu/Kconfig"' drivers/Kconfig
grep -q 'kernelsu/' drivers/Makefile || \
  printf '\nobj-$(CONFIG_KSU) += kernelsu/\n' >> drivers/Makefile

echo "[+] Copying SUSFS v2.3.0 core files..."
cp -f "$REPO_ROOT/susfs/fs/susfs.c" fs/susfs.c
cp -f "$REPO_ROOT/susfs/include/linux/susfs.h" include/linux/susfs.h
cp -f "$REPO_ROOT/susfs/include/linux/susfs_def.h" include/linux/susfs_def.h

echo "[+] Applying kernel patches..."
for p in "$REPO_ROOT"/patches/*.patch; do
  name="$(basename "$p")"
  echo "    -> $name"
  if git apply --check --whitespace=nowarn "$p" 2>/dev/null; then
    git apply --whitespace=nowarn "$p"
  else
    echo "    [!] git apply context shifted for $name; trying 3-way / fuzzy patch..."
    patch -p1 --fuzz=3 --no-backup-if-mismatch < "$p"
  fi
done

echo "[+] Installing ksu_susfs.config fragment..."
cp -f "$REPO_ROOT/configs/ksu_susfs.config" arch/arm64/configs/vendor/xiaomi/ksu_susfs.config

echo "[+] Patching complete."

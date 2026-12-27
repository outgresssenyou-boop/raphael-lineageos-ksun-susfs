# raphael-lineageos-ksun-susfs

Xiaomi Mi 9T Pro (`raphael`) 向けの **公式 LineageOS 24.0（Android 17 / Linux 4.14.357-openela）** に自動追随し、**KernelSU-Next（`legacy` / Manual Hook）＋ SUSFS v2.3.0** 組み込み済みの `boot.img` を GitHub Actions 上で自動ビルド・Release 公開するリポジトリです。

## 自動追随の仕組み

1. **毎日 15:00 JST（06:00 UTC）** に GitHub Actions が [LineageOS Downloads API](https://download.lineageos.org/api/v2/devices/raphael/builds) を確認します。
2. 公式 LineageOS 24.0（`raphael`）の最新 nightly が未ビルドであれば、以下を自動実行します：
   * 公式ビルドの `build-manifest.xml` から **完全一致するカーネルコミット（`LineageOS/android_kernel_xiaomi_sm8150`）** を取得
   * 実機で安定起動確認済みの **KernelSU-Next（`legacy` / Manual Hook）＋ SUSFS v2.3.0** パッチを適用
   * Ubuntu 24.04 の Clang / LLVM（`LLVM=1 LLVM_IAS=1`・ThinLTO + CFI）で `Image.gz` をクロスコンパイル
   * ビルド後の `System.map` で KSU / SUSFS の必須シンボルを自動検証
   * その nightly の公式 `boot.img` を展開し、`ramdisk`・`dtb`・`header_version`・`os_patch_level`・`cmdline` を一切変えずにカーネルだけ差し替えてリパック＆バイト照合
   * **GitHub Releases** に以下を自動公開：
     * `boot-raphael-lineage24-<日付>-ksun<番号>-susfs230.img`（焼き込み用）
     * `stock-boot-lineage24-<日付>-raphael.img`（ロールバック用の純正 `boot.img`）
     * `SHA256SUMS.txt`
3. すでに同じ日付の Release が存在する場合は数秒でスキップします。
4. 将来 LineageOS 側のカーネル更新でパッチが競合した場合は、自動で GitHub Issue を起票して通知します。

## 手動実行（任意の日付や再ビルド）

GitHub の **Actions → Auto Build LineageOS 24.0 Kernel (raphael) → Run workflow** からいつでも手動実行できます。

* `build_date`: 特定日付を指定（例 `20261220`。空欄なら最新の公式 24.0 ビルド）
* `force_rebuild`: 既存 Release を上書き再ビルドしたい場合にチェック
* `ksun_ref`: `hestudio-community/KernelSU-Next` (`legacy`) の使用コミット／ブランチを変更したい場合に指定

## 焼き込み手順（OTA 更新後）

公式 LineageOS を OTA アップデートしたあと、対応する日付の Release から `boot-raphael-lineage24-*.img` をダウンロードして焼きます。

```bash
# まず一時起動テスト（推奨）
fastboot boot boot-raphael-lineage24-<日付>-ksun<番号>-susfs230.img

# 問題なければ本焼き
fastboot flash boot boot-raphael-lineage24-<日付>-ksun<番号>-susfs230.img
fastboot reboot
```

万が一起動しない場合は、同じ Release に同梱の純正 `boot.img` で即座に戻せます：

```bash
fastboot flash boot stock-boot-lineage24-<日付>-raphael.img
fastboot reboot
```

## リポジトリ構成

* `.github/workflows/auto-build.yml` — 日次自動チェック・ビルド・Release 公開・失敗通知ワークフロー
* `scripts/apply_patches.sh` — KernelSU-Next (`legacy`) 統合・SUSFS 配置・パッチ適用スクリプト
* `scripts/repack_boot.py` — 公式 `boot.img` の展開・カーネル差し替え・バイト検証スクリプト
* `patches/` — Linux 4.14.357 (`LineageOS/android_kernel_xiaomi_sm8150`) 向け実機確認済みパッチ群
* `susfs/` — SUSFS v2.3.0 コアソース（`fs/susfs.c`, `include/linux/susfs*.h`）
* `configs/ksu_susfs.config` — KernelSU-Next + SUSFS + OverlayFS の Kconfig フラグメント

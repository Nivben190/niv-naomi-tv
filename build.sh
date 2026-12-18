#!/bin/sh
# Copies the shared UI (www/) into both platform wrappers.
set -e
cd "$(dirname "$0")"
python3 tools/build_bundle.py
rm -rf android/app/src/main/assets/www && mkdir -p android/app/src/main/assets && cp -r www android/app/src/main/assets/www
rm -rf tizen/app && mkdir -p tizen/app && cp -r www/. tizen/app/ && cp tizen/config.xml tizen/icon.png tizen/app/
echo "Android: open android/ in Android Studio (or push to GitHub for an automatic APK)."
echo "Tizen:   import tizen/app into Tizen Studio as a TV web project, then Build Signed Package."

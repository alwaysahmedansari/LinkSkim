# LinkSkim — floating video downloader (v0.1 experiment)

An original native Android floating link bar. LinkSkim is a working title; its name
and trademark availability have not been checked. The experimental downloader uses
youtubedl-android 0.18.1 for permitted public Instagram Reels and direct HTTPS
MP4 downloads for authorized media. It never adds its own watermark and does not
remove existing watermarks or re-encode videos.

## Four-file build

Extract the ZIP and push these four files, preserving directories, to the root of
a GitHub repository (main branch). GitHub Actions runs tests, generates the native
Android project, lints, builds and verifies the debug APK.

- README.md
- tools/build_app.py — embedded original generator/source
- tools/test_app.py — validation tests (Python + compiled Java)
- .github/workflows/android.yml

After Actions → LinkSkim Android → a successful run, download the artifact
`LinkSkim-debug-and-source`. Extract it, then install `LinkSkim-debug.apk` using
Android's usual package installer. It targets arm64-v8a phones (the intended POCO
C85 experiment). Android 10+, SDK 35, AGP 8.7.3, Gradle 8.9, Java 17. The generator
writes 16 files, including sources and license notices; the artifact has the source
tar.gz, debug APK, checksums and available lint report. This workflow does not
automatically commit generated files. Runtime internet is needed for downloads.
No API key, paid hosted service, user account or ads are needed for this prototype.
The Android wrapper bundles native dependencies, so this is not a 30 KB APK;
actual installed size has not been measured.

## Use

1. Open LinkSkim → **Show floating bar**. Grant the standard Android overlay
   permission. Return and tap Show floating bar again. Approve notifications.
2. Copy a link to your own video or a video whose creator and platform permit
   downloading. Tap **Paste** on the floating bar (or use the keyboard's Paste
   action if clipboard access is blocked by Android).
3. Tap the download arrow, review the permission reminder, then tap the check
   mark to confirm the allowed download. You may drag the bar by its handle and
   minimize it to a movable bubble. No Chrome tab is required for supported links.
4. Progress is shown in the overlay and ongoing notification. The cross beside
   the input cancels a running download; the smaller cross below closes the bar.
   Closing the notification's action also closes the bar and cancels the job.
5. On success, find the exact downloaded MP4 in Movies/LinkSkim. The main app can
   open the last saved video in the current process.

## Scope, quality, privacy

- Only explicit single public Reel URLs and direct HTTPS .mp4 URLs are accepted.
  Instagram Reel URLs are canonicalized to remove tracking parameters. No stories,
  private posts, account credentials, browser cookies, custom extractor commands,
  restriction bypass, clipboard polling, AccessibilityService, screen reading,
  background start-on-boot, or watermark removal. No auto-download on paste.
  Use content you own or whose creator and platform allow you to download.
  A creator disabling downloads must be respected; this prototype relies on the
  per-link user confirmation and cannot independently verify every creator's setting.
- Reel download is experimental; the pinned library uses its bundled yt-dlp.
  Age-restricted media must not be accessed. A max-age filter is requested when
  the source exposes age metadata, and the app does not log in. If a Reel needs
  login, is blocked, or the extractor fails, stop; do not try to bypass it.
- The engine selects a single downloadable HTTPS MP4, preferring combined audio
  and video. No FFmpeg module, merging or encoding. Some originals may have
  separate tracks, no audio, or unavailable quality; the app may fail or save
  a video-only format. No promise of original upload resolution, Instagram
  downloads on all links, or access to a watermark-free version. Watermarks
  already present are preserved.
- Direct MP4 path uses HTTPS, checks response/MIME, size, file type and video track,
  and streams bytes into app-private temporary storage. Video is copied unchanged
  into an Android MediaStore pending item and committed only on success.
  Direct file downloads have a 250 MiB limit. The Reel engine also requests this
  limit (when the server provides size metadata), and rejects oversized results.
- Overlay uses Android's normal TYPE_APPLICATION_OVERLAY permission and foreground
  service. No screen reading or global clipboard monitoring. Android can hide
  overlays on sensitive screens; this app respects that. Notification stays visible
  unless the user or system ends the service.
- The floating bar is original, not a clone of Chrome, Google, Seal or Instagram.
  No log-in required. URLs are not sent to an intermediary service controlled
  by us, but the selected host and its intermediaries receive normal requests.
  Link text is not persisted by the app.
- Debug only. No Play Store compliance, trademark, security or release audit
  yet. License: GPL-3.0-only for the original prototype; youtubedl-android is
  GPL-3.0. Review all bundled dependencies and complete corresponding-source
  provision before public APK distribution. See generated THIRD_PARTY.md & LICENSE.

## Manual test checklist

- Turn overlay permission off; app should explain permission, not crash.
- Start overlay from foreground Activity. Switch to Instagram. Reposition bar,
  minimize and expand; tap the input; paste from keyboard; close from notification.
- Try an authorized direct HTTPS MP4 URL first: compare source and saved bytes
  (including resolution) to establish baseline quality. A JPEG, HTML, non-HTTPS
  link or non-video response should fail.
- Try an owned or explicitly allowed public Reel link (no cookies/login).
  If unavailable or audio missing, record the failure; do not bypass restrictions.
- Test cancellation mid-download, no network, denied permissions, app reopen,
  250 MiB cap, Gallery playback, repeated download, and screen rotation.
- Device/firmware testing is especially important on POCO/HyperOS.
- Host tests exercise generation, actual Java URL and MP4 header checks, XML and
  policy/manifest invariants. They do not execute Android UI/network/media code.
  Android SDK build and device test remain pending at delivery.

References:
- https://github.com/yausername/youtubedl-android/tree/0.18.1
- https://github.com/yt-dlp/yt-dlp
- https://central.sonatype.com/artifact/io.github.junkfood02.youtubedl-android/library/0.18.1
- https://developer.android.com/reference/android/view/WindowManager.LayoutParams#TYPE_APPLICATION_OVERLAY
- https://developer.android.com/develop/background-work/services/fgs/service-types#special-use

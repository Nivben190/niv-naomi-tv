package com.hila.livetv;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Thin WebView shell around the shared www/ UI (assets/www). */
public class MainActivity extends Activity {
    private WebView web;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(true);
        // the UI lives in file:///android_asset and pulls playlists/streams from other hosts
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setTextZoom(100);   // the phone's "large font" setting would push the card texts over each other

        web.addJavascriptInterface(new Bridge(), "AndroidApp");
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient());
        setContentView(web);
        hideSystemUi();
        web.loadUrl("file:///android_asset/www/index.html");
        web.requestFocus();
    }

    private void hideSystemUi() {
        getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }

    /** Lets the page lock phones/tablets to landscape while a channel is full screen. */
    private class Bridge {
        @JavascriptInterface
        public void setLandscape(final boolean on) {
            if (getPackageManager().hasSystemFeature(PackageManager.FEATURE_LEANBACK)) return; // TVs are always landscape
            runOnUiThread(() -> setRequestedOrientation(on
                    ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                    : ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED));
        }
    }

    private void js(String code) { web.evaluateJavascript(code, null); }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        int code = e.getKeyCode();
        boolean down = e.getAction() == KeyEvent.ACTION_DOWN;

        if (code == KeyEvent.KEYCODE_BACK || code == KeyEvent.KEYCODE_ESCAPE) {
            if (!down) {
                web.evaluateJavascript("window.tvBack ? window.tvBack() : false", result -> {
                    if (!"true".equals(result)) finish();
                });
            }
            return true;
        }

        int forward = 0;
        switch (code) {
            case KeyEvent.KEYCODE_CHANNEL_UP:   forward = 427; break;
            case KeyEvent.KEYCODE_CHANNEL_DOWN: forward = 428; break;
            case KeyEvent.KEYCODE_PROG_YELLOW:  forward = 405; break;
            case KeyEvent.KEYCODE_PROG_GREEN:   forward = 404; break;
            case KeyEvent.KEYCODE_PROG_RED:     forward = 403; break;
            case KeyEvent.KEYCODE_PROG_BLUE:    forward = 406; break;
            case KeyEvent.KEYCODE_MEDIA_REWIND: forward = 412; break;
            case KeyEvent.KEYCODE_MEDIA_FAST_FORWARD: forward = 417; break;
            case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case KeyEvent.KEYCODE_MEDIA_PLAY:
            case KeyEvent.KEYCODE_MEDIA_PAUSE:  forward = 10252; break;
            case KeyEvent.KEYCODE_INFO:
            case KeyEvent.KEYCODE_MENU:         forward = 13; break;
        }
        if (forward != 0) {
            if (down && e.getRepeatCount() == 0) {
                if (forward == 13) js("window.tvKey && window.tvKey(70)");   // menu/info = favorite toggle
                else js("window.tvKey && window.tvKey(" + forward + ")");
            }
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    @Override protected void onResume() { super.onResume(); hideSystemUi(); web.onResume(); js("window.tvResume && window.tvResume()"); }
    @Override protected void onPause() { web.onPause(); super.onPause(); }
    @Override protected void onDestroy() { if (web != null) web.destroy(); super.onDestroy(); }
}

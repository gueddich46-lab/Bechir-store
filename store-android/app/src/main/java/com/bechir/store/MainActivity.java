package com.bechir.store;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.graphics.Color;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.URLUtil;
import android.widget.Toast;
import android.view.View;
import android.view.WindowInsets;
import java.io.File;
import java.util.Locale;

public class MainActivity extends Activity {
    private WebView web;
    // This preview is bundled with the APK. It does not change the published site.
    private static final String STORE = "file:///android_asset/index.html";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.WHITE);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        web = new WebView(this);
        if (Build.VERSION.SDK_INT >= 30) {
            web.setFitsSystemWindows(false);
            web.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets bars = insets.getInsets(
                    WindowInsets.Type.statusBars() | WindowInsets.Type.navigationBars()
                    | WindowInsets.Type.displayCutout());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return insets;
            });
        } else {
            web.setFitsSystemWindows(true);
        }
        setContentView(web);
        web.requestApplyInsets();
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setUserAgentString(settings.getUserAgentString() + " BECHIR_STORE_ANDROID");
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, String url) {
                return handle(url);
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, android.webkit.WebResourceRequest request) {
                if (!request.isForMainFrame()) return true;
                return handle(request.getUrl().toString());
            }
        });
        web.setDownloadListener((url, ua, disposition, mime, length) -> {
            if (isApkDownload(url)) download(url, ua, disposition);
            else Toast.makeText(this, "رابط التنزيل غير معتمد", Toast.LENGTH_LONG).show();
        });
        if (state == null || web.restoreState(state) == null) web.loadUrl(STORE);
    }

    private boolean handle(String url) {
        Uri uri = Uri.parse(url);
        if ("file".equals(uri.getScheme()) && "/android_asset/index.html".equals(uri.getPath())) return false;
        if (isApkDownload(url)) { download(url, null, null); return true; }
        if ("https".equalsIgnoreCase(uri.getScheme())) {
            try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
            catch (Exception ignored) { Toast.makeText(this, "تعذر فتح الرابط", Toast.LENGTH_LONG).show(); }
        }
        return true;
    }

    private boolean isApkDownload(String url) {
        if (url == null) return false;
        Uri uri = Uri.parse(url);
        String host = uri.getHost() == null ? "" : uri.getHost().toLowerCase(Locale.ROOT);
        String path = uri.getPath() == null ? "" : uri.getPath().toLowerCase(Locale.ROOT);
        if (!"https".equalsIgnoreCase(uri.getScheme()) || !path.endsWith(".apk")) return false;
        return (host.equals("gueddich46-lab.github.io") && path.startsWith("/bechir-store/downloads/"))
            || (host.equals("github.com") && path.startsWith("/gueddich46-lab/") && path.contains("/releases/download/"))
            || (host.equals("raw.githubusercontent.com") && path.startsWith("/gueddich46-lab/"));
    }

    private void download(String url, String ua, String disposition) {
        try {
            if (!isApkDownload(url)) throw new IllegalArgumentException("Unapproved APK link");
            String filename = URLUtil.guessFileName(url, disposition, "application/vnd.android.package-archive")
                .replaceAll("[^a-zA-Z0-9._-]", "_");
            if (!filename.toLowerCase(Locale.ROOT).endsWith(".apk")) filename = "application.apk";
            // Preserve original APK name when possible; never overwrite a prior download.
            File folder = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
            if (new File(folder, filename).exists()) {
                filename = filename.substring(0, filename.length() - 4) + "-" + System.currentTimeMillis() + ".apk";
            }
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
            request.setTitle(filename);
            request.setDescription("BECHIR STORE");
            request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            request.setMimeType("application/vnd.android.package-archive");
            if (ua != null) request.addRequestHeader("User-Agent", ua);
            request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename);
            DownloadManager manager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
            manager.enqueue(request);
            Toast.makeText(this, "بدأ تنزيل " + filename, Toast.LENGTH_LONG).show();
        } catch (Exception ignored) {
            Toast.makeText(this, "تعذر بدء التنزيل. تحقق من الاتصال والأذونات.", Toast.LENGTH_LONG).show();
        }
    }

    @Override protected void onSaveInstanceState(Bundle outState) {
        web.saveState(outState);
        super.onSaveInstanceState(outState);
    }
    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
    @Override protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }
}

package com.bechir.store;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.graphics.Color;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.URLUtil;
import android.widget.Toast;
import android.view.View;
import android.view.WindowInsets;
import java.io.File;
import java.util.HashMap;
import java.util.Locale;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final String STORE = "file:///android_asset/index.html";
    private static final String SHARE = "https://gueddich46-lab.github.io/Bechir-store/download.html";
    private static final String MIME = "application/vnd.android.package-archive";
    // Generated from the owner's approved 15 APK links; the bridge cannot accept arbitrary URLs.
    private static final String[] URLS = {"https://gueddich46-lab.github.io/Bechir-store/downloads/BECHIR-LIVE.apk",
        "https://github.com/gueddich46-lab/BechirAssistant/releases/download/assistant-v7.9.3-light/BECHIR-ASSISTANT-7.9.3-LIGHT.apk",
        "https://github.com/gueddich46-lab/BECHIR-CONNECT/releases/download/connect-v0.7/BECHIR-CONNECT-0.7.apk",
        "https://github.com/gueddich46-lab/BECHIR-SYSTEM/releases/download/ultra-v1.0.3/BECHIR-SYSTEM-ULTRA-1.0.3.apk",
        "https://github.com/gueddich46-lab/BechirShop/releases/download/shop-apks/BECHIR-SHOP.apk",
        "https://github.com/gueddich46-lab/BechirShop/releases/download/shop-apks/BECHIR-SHOP-PRO.apk",
        "https://github.com/gueddich46-lab/BechirStock/releases/download/stock-download/BECHIR-STOCK.apk",
        "https://gueddich46-lab.github.io/Bechir-store/downloads/app-debug.apk",
        "https://gueddich46-lab.github.io/Bechir-store/downloads/BECHIR-KEYBOARD.apk",
        "https://github.com/gueddich46-lab/Bechir-store/releases/download/bechir-mushaf-offline-v1.1/app-debug.apk",
        "https://github.com/gueddich46-lab/bechir-note/releases/download/v1.0-store-icon/BECHIR-NOTE.apk",
        "https://github.com/gueddich46-lab/nour-alqalb/releases/download/v1.0-store-icon/Nour-Alqalb.apk",
        "https://raw.githubusercontent.com/gueddich46-lab/-bouh-alqalam/refs/heads/main/downloads/bouh-alqalam.apk",
        "https://github.com/gueddich46-lab/abqari-ai/releases/download/abqari-v8.6.7-memory/ABQARI-AI-8.6.7-MEMORY.apk",
        "https://gueddich46-lab.github.io/Bechir-store/downloads/BECHIR-MONEY.apk"};
    private static final String[] TITLES = {"BECHIR LIVE",
        "BECHIR ASSISTANT",
        "BECHIR CONNECT",
        "BECHIR SYSTEM ULTRA",
        "BECHIR SHOP",
        "BECHIR SHOP PRO",
        "BECHIR STOCK",
        "كراس بشير",
        "BECHIR KEYBOARD",
        "مصحف بشير",
        "BECHIR NOTE",
        "نور القلب",
        "بوح القلم",
        "عبقري AI",
        "BECHIR MONEY"};
    private WebView web;
    private Transfers transfers;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.WHITE);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        web = new WebView(this);
        if (Build.VERSION.SDK_INT >= 30) {
            web.setFitsSystemWindows(false);
            web.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.statusBars()
                        | WindowInsets.Type.navigationBars() | WindowInsets.Type.displayCutout());
                view.setPadding(bars.left,bars.top,bars.right,bars.bottom);
                return insets;
            });
        } else { web.setFitsSystemWindows(true); }
        setContentView(web);
        web.requestApplyInsets();
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        // The only web document is the immutable bundled catalog. Native DownloadManager performs downloads.
        s.setBlockNetworkLoads(true);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setUserAgentString(s.getUserAgentString()+" BECHIR_STORE_ANDROID");
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        transfers = new Transfers();
        web.addJavascriptInterface(transfers,"BechirDownloads");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view,String url) { return handle(url); }
            @Override public boolean shouldOverrideUrlLoading(WebView view,android.webkit.WebResourceRequest request) {
                return !request.isForMainFrame() || handle(request.getUrl().toString());
            }
        });
        web.setDownloadListener((url,ua,disposition,mime,length)->{
            int index=indexOf(url);
            if(index>=0) transfers.start(index);
            else toast("رابط التنزيل غير معتمد");
        });
        // On every launch use the bundled page only; no untrusted restored remote history.
        web.loadUrl(STORE);
    }
    private int indexOf(String url) {
        for(int i=0;i<URLS.length;i++) if(URLS[i].equals(url)) return i;
        return -1;
    }
    private boolean handle(String url) {
        Uri u=Uri.parse(url);
        if ("file".equals(u.getScheme()) && "/android_asset/index.html".equals(u.getPath())) return false;
        int index=indexOf(url);
        if(index>=0){transfers.start(index);return true;}
        if(SHARE.equals(url)){
            try { startActivity(new Intent(Intent.ACTION_VIEW,u)); }
            catch(Exception ignored){toast("تعذر فتح رابط المتجر");}
        }
        return true;
    }
    private void toast(String text){runOnUiThread(()->Toast.makeText(this,text,Toast.LENGTH_LONG).show());}

    public class Transfers {
        private final DownloadManager manager=(DownloadManager)getSystemService(Context.DOWNLOAD_SERVICE);
        private final SharedPreferences prefs=getSharedPreferences("bechir_transfers",MODE_PRIVATE);
        private final HashMap<Long,Boolean> validated=new HashMap<>();
        private boolean validIndex(int i){return i>=0&&i<URLS.length;}
        private String idKey(int i){return "id_"+i;}
        private String nameKey(int i){return "file_"+i;}
        private long id(int i){return prefs.getLong(idKey(i),-1);}
        private File file(int i){
            String name=prefs.getString(nameKey(i),"");
            File directory=getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            return directory==null||name.isEmpty()?null:new File(directory,name);
        }
        private JSONObject object(String state,long bytes,long total,String message){
            JSONObject result=new JSONObject();
            try {result.put("state",state);result.put("bytes",bytes);result.put("total",total);result.put("message",message);}catch(Exception ignored){}
            return result;
        }
        private String response(JSONObject status,String message){
            JSONObject result=new JSONObject();
            try{result.put("status",status);result.put("message",message);}catch(Exception ignored){}
            return result.toString();
        }
        private String failure(int reason){
            if(reason==DownloadManager.ERROR_INSUFFICIENT_SPACE)return "المساحة غير كافية.";
            if(reason==DownloadManager.ERROR_FILE_ALREADY_EXISTS)return "يوجد ملف بهذا الاسم. أعد المحاولة.";
            if(reason==404||reason==410)return "رابط الملف غير متاح حالياً.";
            if(reason==401||reason==403)return "المصدر رفض تنزيل الملف.";
            return "تعذر التنزيل. تحقق من الاتصال ثم أعد المحاولة.";
        }
        private JSONObject status(int i){
            if(!validIndex(i)||id(i)<0)return object("idle",0,-1,"");
            long transferId=id(i);
            try(Cursor cursor=manager.query(new DownloadManager.Query().setFilterById(transferId))){
                if(cursor==null || !cursor.moveToFirst())return object("failed",0,-1,"لم يعد الملف متاحاً. أعد التنزيل.");
                int st=cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
                long bytes=cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
                long total=cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES));
                if(st==DownloadManager.STATUS_PENDING)return object("queued",bytes,total,"");
                if(st==DownloadManager.STATUS_RUNNING)return object("running",bytes,total,"");
                if(st==DownloadManager.STATUS_PAUSED)return object("paused",bytes,total,"");
                if(st==DownloadManager.STATUS_FAILED)return object("failed",bytes,total,failure(cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))));
                if(st==DownloadManager.STATUS_SUCCESSFUL){
                    File f=file(i);
                    if(f==null||!f.isFile()||f.length()==0)return object("failed",0,-1,"الملف لم يعد موجوداً.");
                    // Validate the downloaded archive once; Android's installer independently verifies signing.
                    Boolean ok=validated.get(transferId);
                    if(ok==null) {
                        PackageInfo apk=getPackageManager().getPackageArchiveInfo(f.getAbsolutePath(),0);
                        ok=apk!=null;
                        validated.put(transferId,ok);
                    }
                    if(!ok)return object("failed",bytes,total,"المصدر أعاد ملفاً غير صالح للتثبيت.");
                    return object("ready",f.length(),f.length(),"");
                }
            }catch(Exception ignored){return object("unknown",0,-1,"تعذر قراءة حالة التنزيل مؤقتاً.");}
            return object("failed",0,-1,"تعذر قراءة حالة التنزيل.");
        }

        @JavascriptInterface public synchronized String snapshot(){
            JSONObject result=new JSONObject();
            for(int i=0;i<URLS.length;i++)if(id(i)>=0)try{result.put(String.valueOf(i),status(i));}catch(Exception ignored){}
            return result.toString();
        }
        @JavascriptInterface public synchronized String start(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"لا يوجد APK لهذا التطبيق.");
            JSONObject now=status(i);String state=now.optString("state");
            if("running".equals(state)||"queued".equals(state)||"paused".equals(state)||"ready".equals(state)||"unknown".equals(state))return response(now,"");
            // Delete only a previously failed transfer belonging to this app, never a completed user file.
            if(id(i)>=0&&"failed".equals(state)){
                try{manager.remove(id(i));}catch(Exception ignored){}
                validated.remove(id(i));
                prefs.edit().remove(idKey(i)).remove(nameKey(i)).commit();
            }
            try{
                String base=URLUtil.guessFileName(URLS[i],null,MIME).replaceAll("[^a-zA-Z0-9._-]","_");
                if(!base.toLowerCase(Locale.ROOT).endsWith(".apk"))base="application.apk";
                String filename="bechir-"+i+"-"+System.currentTimeMillis()+"-"+base;
                DownloadManager.Request r=new DownloadManager.Request(Uri.parse(URLS[i]));
                r.setTitle(TITLES[i]);r.setDescription("BECHIR STORE");
                r.setMimeType(MIME);
                r.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                r.setDestinationInExternalFilesDir(MainActivity.this,Environment.DIRECTORY_DOWNLOADS,filename);
                long downloadId=manager.enqueue(r);
                prefs.edit().putLong(idKey(i),downloadId).putString(nameKey(i),filename).commit();
                return response(object("queued",0,-1,""),"");
            }catch(Exception ignored){return response(object("failed",0,-1,"تعذر بدء التنزيل."),"تعذر بدء التنزيل. تحقق من الاتصال والمساحة.");}
        }
        @JavascriptInterface public synchronized String cancel(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"");
            JSONObject now=status(i);String state=now.optString("state");
            if(!"running".equals(state)&&!"queued".equals(state)&&!"paused".equals(state))return response(now,"");
            try{
                manager.remove(id(i));validated.remove(id(i));
                prefs.edit().remove(idKey(i)).remove(nameKey(i)).commit();
                return response(object("idle",0,-1,""),"تم إلغاء التنزيل.");
            }catch(Exception ignored){return response(status(i),"تعذر إلغاء التنزيل.");}
        }
        @JavascriptInterface public synchronized String install(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"");
            JSONObject now=status(i);
            if(!"ready".equals(now.optString("state")))return response(now,"انتظر اكتمال تنزيل ملف صالح.");
            // Explicit user action only. Android owns all permission and installation confirmation screens.
            if(!getPackageManager().canRequestPackageInstalls()){
                runOnUiThread(()->{
                    try{startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));}
                    catch(Exception ignored){toast("افتح إعدادات Android للسماح بالتثبيت من متجر بشير.");}
                });
                return response(now,"إذا رغبت في التثبيت، اسمح به في إعدادات Android ثم عد واضغط تثبيت التطبيق.");
            }
            Uri uri=manager.getUriForDownloadedFile(id(i));
            if(uri==null)return response(now,"تعذر الوصول إلى الملف المنزّل.");
            runOnUiThread(()->{
                try{
                    Intent intent=new Intent(Intent.ACTION_VIEW);
                    intent.setDataAndType(uri,MIME);
                    intent.setClipData(ClipData.newRawUri("APK",uri));
                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(intent);
                }catch(Exception ignored){toast("تعذر فتح مثبت Android.");}
            });
            return response(now,"أكّد التثبيت في نافذة Android إذا رغبت.");
        }
    }

    @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
    @Override protected void onDestroy(){if(web!=null){web.removeJavascriptInterface("BechirDownloads");web.destroy();}super.onDestroy();}
}

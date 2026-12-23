package com.bechir.store;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.os.SystemClock;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.security.MessageDigest;
import java.util.TreeSet;
import org.json.JSONArray;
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
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.os.Handler;
import android.os.Looper;
import java.io.File;
import java.util.HashMap;
import java.util.Locale;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final String STORE = "file:///android_asset/index.html";
    private static final String SHARE = "https://gueddich46-lab.github.io/Bechir-store/download.html";
    private static final String MIME = "application/vnd.android.package-archive";
    private WebView web;
    private Transfers transfers;
    private android.media.MediaPlayer boboPlayer;
    private android.media.AudioFocusRequest boboFocus;
    private final java.util.concurrent.atomic.AtomicLong boboVoiceSequence=new java.util.concurrent.atomic.AtomicLong();
    private boolean boboForeground;
    private final android.media.AudioAttributes boboAudioAttributes=new android.media.AudioAttributes.Builder()
        .setUsage(android.media.AudioAttributes.USAGE_ASSISTANT)
        .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build();
    private void stopBoboVoice(){
        android.media.MediaPlayer old=boboPlayer;boboPlayer=null;
        android.media.AudioFocusRequest focus=boboFocus;boboFocus=null;
        if(old!=null){try{old.release();}catch(RuntimeException ignored){}}
        if(focus!=null){
            try{android.media.AudioManager manager=getSystemService(android.media.AudioManager.class);
                if(manager!=null)manager.abandonAudioFocusRequest(focus);
            }catch(RuntimeException ignored){}
        }
    }
    private boolean acquireBoboFocus(android.media.MediaPlayer player){
        android.media.AudioManager manager=getSystemService(android.media.AudioManager.class);
        if(manager==null)return false;
        android.media.AudioFocusRequest focus=new android.media.AudioFocusRequest.Builder(android.media.AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
            .setAudioAttributes(boboAudioAttributes)
            .setWillPauseWhenDucked(true)
            .setAcceptsDelayedFocusGain(false)
            .setOnAudioFocusChangeListener(change->{
                if(boboPlayer==player&&change<0)stopBoboVoice();
            },startupHandler).build();
        boboFocus=focus;
        return manager.requestAudioFocus(focus)==android.media.AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
    }
    private void playAm6Clip(String text,long request){
        if(request!=boboVoiceSequence.get()||!boboForeground||isFinishing()||isDestroyed())return;
        stopBoboVoice();
        // Only generated AM6 clips. Unknown future descriptions get a generic
        // same-voice prompt while the complete text stays on screen.
        android.content.res.AssetFileDescriptor opened;
        try{opened=getAssets().openFd(BoboAm6Key.forText(text));}
        catch(java.io.IOException absent){
            try{opened=getAssets().openFd("am6/fallback.ogg");}
            catch(java.io.IOException unavailable){toast("صوت AM6 غير متاح");return;}
        }
        try(android.content.res.AssetFileDescriptor clip=opened){
            android.media.MediaPlayer p=new android.media.MediaPlayer();boboPlayer=p;
            p.setAudioAttributes(boboAudioAttributes);
            p.setDataSource(clip.getFileDescriptor(),clip.getStartOffset(),clip.getLength());
            p.setOnPreparedListener(player->{
                if(boboPlayer!=player)return;
                if(request!=boboVoiceSequence.get()||!boboForeground||isFinishing()||isDestroyed()){stopBoboVoice();return;}
                try{
                    if(!acquireBoboFocus(player)){stopBoboVoice();return;}
                    if(boboPlayer==player)player.start();
                }catch(RuntimeException failure){stopBoboVoice();}
            });
            p.setOnCompletionListener(player->{if(boboPlayer==player)stopBoboVoice();});
            p.setOnErrorListener((player,what,extra)->{if(boboPlayer==player){stopBoboVoice();if(boboForeground)toast("تعذر تشغيل صوت AM6");}return true;});
            p.prepareAsync();
        }catch(java.io.IOException|RuntimeException failure){
            stopBoboVoice();
            if(boboForeground)toast("تعذر تشغيل صوت AM6");
        }
    }
    public final class BoboVoice {
        @JavascriptInterface public void say(String text){
            if(text==null||text.length()>300||text.trim().isEmpty())return;
            long request=boboVoiceSequence.incrementAndGet();
            runOnUiThread(()->playAm6Clip(text,request));
        }
        @JavascriptInterface public void stop(){
            long request=boboVoiceSequence.incrementAndGet();
            runOnUiThread(()->{if(request==boboVoiceSequence.get())stopBoboVoice();});
        }
    }
    // Store theme is mirrored out of WebView storage so the native launch frame,
    // Android starting window and system bars can paint the saved colors immediately.
    private static final int STORE_LIGHT=Color.WHITE;
    private static final int STORE_DARK=0xff101526;
    private volatile boolean startupDark;
    private android.graphics.drawable.GradientDrawable startupHalo;
    private SharedPreferences themePrefs(){return getSharedPreferences("bechir_appearance",MODE_PRIVATE);}
    private boolean systemDark(){return (getResources().getConfiguration().uiMode & android.content.res.Configuration.UI_MODE_NIGHT_MASK)==android.content.res.Configuration.UI_MODE_NIGHT_YES;}
    private int surface(boolean dark){return dark?STORE_DARK:STORE_LIGHT;}
    private void applyStoreTheme(boolean dark){
        startupDark=dark;
        int color=surface(dark);
        getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(color));
        getWindow().setStatusBarColor(color);getWindow().setNavigationBarColor(color);
        int lightFlags=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        View decor=getWindow().getDecorView();
        decor.setSystemUiVisibility(dark?decor.getSystemUiVisibility()&~lightFlags:decor.getSystemUiVisibility()|lightFlags);
        if(Build.VERSION.SDK_INT>=29){getWindow().setStatusBarContrastEnforced(false);getWindow().setNavigationBarContrastEnforced(false);}
        if(startupRoot!=null)startupRoot.setBackgroundColor(color);
        if(startupHalo!=null)startupHalo.setColors(dark?new int[]{0xff3b285c,0xff201d36,STORE_DARK}:new int[]{0xfff0eaff,0xfff9f6ff,STORE_LIGHT});
        if(web!=null)web.setBackgroundColor(color);
    }
    public final class StoreThemeBridge {
        @JavascriptInterface public String getTheme(){return themePrefs().getString("theme","");}
        @JavascriptInterface public String getStartupTheme(){return startupDark?"dark":"light";}
        @JavascriptInterface public void setTheme(String theme){
            if(!"dark".equals(theme)&&!"light".equals(theme))return;
            SharedPreferences prefs=themePrefs();String previous=prefs.getString("theme","");
            if(!theme.equals(previous))prefs.edit().putString("theme",theme).apply();
            runOnUiThread(()->{
                if(isFinishing()||isDestroyed()||!theme.equals(themePrefs().getString("theme","")))return;
                boolean dark="dark".equals(theme);applyStoreTheme(dark);
                // Android 12+ retains per-app night mode for the next process launch,
                // including the OS splash screen before this Activity is created.
                if(!theme.equals(previous)&&Build.VERSION.SDK_INT>=31){
                    android.app.UiModeManager manager=getSystemService(android.app.UiModeManager.class);
                    if(manager!=null)manager.setApplicationNightMode(dark?android.app.UiModeManager.MODE_NIGHT_YES:android.app.UiModeManager.MODE_NIGHT_NO);
                }
            });
        }
    }
    private FrameLayout startupRoot;
    private FrameLayout startupCover;
    private boolean startupReleased;
    private final Handler startupHandler = new Handler(Looper.getMainLooper());
    private final Runnable startupFailsafe = () -> releaseStartup();

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        String savedTheme=themePrefs().getString("theme","");
        startupDark="dark".equals(savedTheme)||savedTheme.isEmpty()&&systemDark();
        applyStoreTheme(startupDark);
        // Render the approved artwork natively while the local WebView initializes.
        startupRoot = new FrameLayout(this);
        startupRoot.setBackgroundColor(surface(startupDark));
        startupCover = new FrameLayout(this);
        android.graphics.drawable.GradientDrawable boboHalo=new android.graphics.drawable.GradientDrawable();
        startupHalo=boboHalo;
        boboHalo.setColors(startupDark?new int[]{0xff3b285c,0xff201d36,STORE_DARK}:new int[]{0xfff0eaff,0xfff9f6ff,STORE_LIGHT});
        boboHalo.setGradientType(android.graphics.drawable.GradientDrawable.RADIAL_GRADIENT);
        boboHalo.setGradientCenter(.5f,.48f);
        boboHalo.setGradientRadius(260f*getResources().getDisplayMetrics().density);
        startupCover.setBackground(boboHalo);
        startupCover.setClickable(true);
        ImageView startupRobot = new ImageView(this);
        startupRobot.setImageResource(R.drawable.store_intro_robot);
        startupRobot.setScaleType(ImageView.ScaleType.FIT_CENTER);
        startupRobot.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        float density = getResources().getDisplayMetrics().density;
        android.widget.LinearLayout introScene=new android.widget.LinearLayout(this);
        introScene.setOrientation(android.widget.LinearLayout.VERTICAL);
        introScene.setGravity(Gravity.CENTER);
        startupCover.addView(introScene,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
        android.widget.LinearLayout.LayoutParams robotParams = new android.widget.LinearLayout.LayoutParams(
                Math.round(140*density), Math.round(140*density*262/224));
        introScene.addView(startupRobot,robotParams);
        startupCover.addOnLayoutChangeListener((view,l,t,r,b,ol,ot,or,ob) -> {
            boboHalo.setGradientRadius(Math.max(1,Math.min(r-l,b-t)*.62f));
            int width = Math.round(Math.min(Math.min(196*density, Math.max(140*density,(r-l)*.43f)),(b-t)*.46f));
            if(width<=0 || robotParams.width==width) return;
            robotParams.width=width; robotParams.height=Math.round(width*262f/224f);
            startupRobot.setLayoutParams(robotParams);
        });
        startupRoot.addView(startupCover, new FrameLayout.LayoutParams(-1,-1));
        setContentView(startupRoot);
        web = new WebView(this);
        web.setBackgroundColor(surface(startupDark));
        if (Build.VERSION.SDK_INT >= 30) {
            startupRoot.setFitsSystemWindows(false);
            startupRoot.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.statusBars()
                        | WindowInsets.Type.navigationBars() | WindowInsets.Type.displayCutout());
                view.setPadding(bars.left,bars.top,bars.right,bars.bottom);
                return insets;
            });
        } else { startupRoot.setFitsSystemWindows(true); }
        startupRoot.addView(web,0,new FrameLayout.LayoutParams(-1,-1));
        startupRoot.requestApplyInsets();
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
        s.setUserAgentString(s.getUserAgentString()+" BECHIR_STORE_ANDROID BECHIR_STORE_STARTUP");
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        transfers = new Transfers();
        web.addJavascriptInterface(transfers,"BechirDownloads");
        web.addJavascriptInterface(new BoboVoice(),"BechirVoice");
        web.addJavascriptInterface(new StoreThemeBridge(),"BechirTheme");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView view,String url) {
                if (!STORE.equals(url) || startupReleased || isFinishing() || isDestroyed()) return;
                // Wait for actual artwork pixels, not just document load completion.
                prepareStartup(view);
            }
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
        startupHandler.postDelayed(startupFailsafe,5000);
        web.loadUrl(STORE);
    }
    private void prepareStartup(WebView view){
        if(startupReleased||isFinishing()||isDestroyed()||view!=web)return;
        view.evaluateJavascript("!!(window.bechirPrepareEntrance&&window.bechirPrepareEntrance())",ready->{
            if(startupReleased||isFinishing()||isDestroyed()||view!=web)return;
            if("true".equals(ready)){
                // The web renderer has drawn BO-BO (or decoded the fallback).
                // Wait until that frame is composited before removing the native cover.
                view.postVisualStateCallback(1L,new WebView.VisualStateCallback(){
                    @Override public void onComplete(long requestId){releaseStartup();}
                });
            }else startupHandler.postDelayed(()->prepareStartup(view),50);
        });
    }
    private void releaseStartup(){
        if(startupReleased || isFinishing() || isDestroyed())return;
        startupReleased=true;
        startupHandler.removeCallbacks(startupFailsafe);
        if(startupCover!=null){startupRoot.removeView(startupCover);startupCover=null;startupHalo=null;}
        // One handoff only: start the existing blink and hop after the cover is removed.
        if(web!=null)web.evaluateJavascript("if(window.bechirBeginEntrance)window.bechirBeginEntrance();",null);
    }
    private int indexOf(String url) {return transfers==null?-1:transfers.indexOfUrl(url);}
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
        private final CatalogStore catalog=new CatalogStore(MainActivity.this);
        private boolean catalogLoading=false;private String catalogStatus="محفوظ محلياً";
        private final HashMap<Integer,JSONObject> appCache=new HashMap<>();
        private long cacheTime=0;
        private int flags(){return Build.VERSION.SDK_INT>=28?PackageManager.GET_SIGNING_CERTIFICATES:PackageManager.GET_SIGNATURES;}
        private long code(PackageInfo p){return Build.VERSION.SDK_INT>=28?p.getLongVersionCode():p.versionCode;}
        private TreeSet<String> signers(PackageInfo p){
            TreeSet<String> result=new TreeSet<>();
            if(p==null)return result;
            try{
                Signature[] ss=Build.VERSION.SDK_INT>=28?(p.signingInfo==null?null:p.signingInfo.getApkContentsSigners()):p.signatures;
                if(ss!=null)for(Signature s:ss){
                    byte[] hash=MessageDigest.getInstance("SHA-256").digest(s.toByteArray());
                    StringBuilder hex=new StringBuilder();for(byte b:hash)hex.append(String.format(Locale.ROOT,"%02x",b&255));
                    result.add(hex.toString());
                }
            }catch(Exception e){result.clear();}
            return result;
        }
        private TreeSet<String> expected(JSONObject m){
            TreeSet<String> r=new TreeSet<>();if(m==null)return r;
            JSONArray a=m.optJSONArray("signers");if(a!=null)for(int k=0;k<a.length();k++)r.add(a.optString(k));return r;
        }
        private PackageInfo installed(String name){
            if(name==null||name.isEmpty())return null;
            try{return getPackageManager().getPackageInfo(name,flags());}catch(PackageManager.NameNotFoundException e){return null;}
        }
        private PackageInfo archive(int i){
            File f=file(i);if(f==null||!f.isFile())return null;
            return getPackageManager().getPackageArchiveInfo(f.getAbsolutePath(),flags());
        }
        private boolean matches(PackageInfo apk,JSONObject metadata){
            if(apk==null||signers(apk).isEmpty())return false;
            return metadata==null||(apk.packageName.equals(metadata.optString("package"))&&signers(apk).equals(expected(metadata))&&code(apk)==metadata.optLong("code"));
        }
        private boolean checksum(int i,JSONObject m){
            if(m==null||m.optString("sha256").isEmpty())return true;
            try(InputStream in=new java.io.FileInputStream(file(i))){
                MessageDigest digest=MessageDigest.getInstance("SHA-256");byte[] b=new byte[32768];int n;while((n=in.read(b))!=-1)digest.update(b,0,n);
                StringBuilder hex=new StringBuilder();for(byte x:digest.digest())hex.append(String.format(Locale.ROOT,"%02x",x&255));return hex.toString().equals(m.optString("sha256"));
            }catch(Exception e){return false;}
        }
        private synchronized int indexOfUrl(String url){for(int i=0;i<catalog.apps.length();i++)if(validIndex(i)&&catalog.url(i).equals(url))return i;return -1;}
        @JavascriptInterface public synchronized int catalogRevision(){return catalog.revision;}
        @JavascriptInterface public synchronized String catalogApps(){return catalog.apps.toString();}
        @JavascriptInterface public synchronized String catalogInfo(){
            JSONObject o=new JSONObject();try{o.put("revision",catalog.revision);o.put("status",catalogStatus);o.put("loading",catalogLoading);}catch(Exception ignored){}return o.toString();
        }
        @JavascriptInterface public synchronized void refreshCatalog(){
            if(catalogLoading)return;catalogLoading=true;catalogStatus="جارٍ التحقق من الكتالوج...";
            new Thread(()->{
                try{
                    JSONObject next=catalog.fetch();
                    synchronized(Transfers.this){
                        if(next.optInt("revision")==catalog.revision){catalogStatus="الكتالوج محدّث";return;}
                        if(!catalog.validate(next)){catalogStatus="تعذر التحقق من الكتالوج الجديد؛ النسخة المحفوظة تعمل";return;}
                        // Never swap the download index or link while a transfer is active.
                        for(int i=0;i<catalog.apps.length();i++)if(validIndex(i)){
                            String state=status(i).optString("state");
                            if("running".equals(state)||"queued".equals(state)||"paused".equals(state)||"unknown".equals(state)){
                                catalogStatus="يمكن تحديث الكتالوج بعد اكتمال التنزيل";return;
                            }
                        }
                        if(catalog.apply(next,true)){appCache.clear();validated.clear();cacheTime=0;catalogStatus="الكتالوج محدّث";}
                    }
                }catch(Exception e){synchronized(Transfers.this){catalogStatus="تعذر الاتصال؛ الكتالوج المحفوظ يعمل";}}
                finally{synchronized(Transfers.this){catalogLoading=false;}}
            },"BECHIR-Catalog").start();
        }
        private synchronized void invalidateApps(){appCache.clear();cacheTime=0;}
        private JSONObject metadata(int i){return catalog.metadata(i);}
        private JSONObject appState(int i,boolean fresh){
            long now=SystemClock.elapsedRealtime();if(fresh||now-cacheTime>4000){appCache.clear();cacheTime=now;}
            if(appCache.containsKey(i))return appCache.get(i);
            JSONObject r=new JSONObject();
            try{
                JSONObject m=metadata(i);
                if(m==null){r.put("kind","unverified");}
                else{
                    String pkg=m.optString("package");PackageInfo installed=installed(pkg);
                    r.put("availableVersion",m.optString("label"));r.put("availableCode",m.optLong("code"));
                    if(installed==null)r.put("kind","available");
                    else{
                        r.put("installedVersion",installed.versionName==null?"":installed.versionName);
                        r.put("installedCode",code(installed));
                        if(!signers(installed).equals(expected(m)))r.put("kind","conflict");
                        else if(code(installed)<m.optLong("code"))r.put("kind","update");
                        else r.put("kind",getPackageManager().getLaunchIntentForPackage(pkg)!=null?"installed":"installedNoLaunch");
                    }
                }
            }catch(Exception e){try{r.put("kind","unverified");}catch(Exception ignored){}}
            appCache.put(i,r);return r;
        }
        private JSONObject merged(int i){
            JSONObject s=status(i), app=appState(i,false);
            if("ready".equals(s.optString("state"))){
                String kind=app.optString("kind");
                long transferId=id(i);
                String seen="installed_seen_"+catalog.transferKey(i);
                if("installed".equals(kind)||"installedNoLaunch".equals(kind)){
                    if(prefs.getLong(seen,-1)!=transferId)prefs.edit().putLong(seen,transferId).apply();
                }else if("available".equals(kind)&&prefs.getLong(seen,-1)==transferId){
                    // A verified installed version was observed; the app has since been removed.
                    // Remove only the store's own cached download, never user files.
                    if(removeTransfer(i))s=object("idle",0,-1,"");
                }
            }
            try{s.put("app",app);}catch(Exception ignored){}return s;
        }
        private boolean removeTransfer(int i){
            long transferId=id(i);
            if(transferId<0)return false;
            File f=file(i);
            try{
                manager.remove(transferId);
                if(f!=null&&f.isFile()&&!f.delete())return false;
                validated.remove(transferId);
                return prefs.edit().remove(idKey(i)).remove(nameKey(i)).remove("installed_seen_"+catalog.transferKey(i)).commit();
            }catch(Exception e){return false;}
        }
        @JavascriptInterface public synchronized String discard(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"");
            if(!"ready".equals(status(i).optString("state")))return response(merged(i),"الملف غير جاهز للحذف.");
            if(!removeTransfer(i))return response(merged(i),"تعذر حذف ملف التنزيل.");
            return response(merged(i),"تم حذف ملف التنزيل من المتجر.");
        }
        @JavascriptInterface public synchronized String uninstall(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"");
            JSONObject m=metadata(i);String kind=appState(i,true).optString("kind");
            if(m==null||!("installed".equals(kind)||"installedNoLaunch".equals(kind)||"update".equals(kind)))
                return response(merged(i),"لم يتم التحقق من التطبيق المثبت.");
            String state=status(i).optString("state");
            if("queued".equals(state)||"running".equals(state)||"paused".equals(state)||"unknown".equals(state))
                return response(merged(i),"أوقف التنزيل قبل إزالة التطبيق.");
            String pkg=m.optString("package");
            // Exact verified catalog package only; Android's own uninstaller requests confirmation.
            if(pkg.isEmpty()||pkg.equals(getPackageName()))return response(merged(i),"لا يمكن إزالة هذا التطبيق من هنا.");
            PackageInfo installed=installed(pkg);
            if(installed==null||!signers(installed).equals(expected(m)))return response(merged(i),"لم يتم التحقق من توقيع التطبيق المثبت.");
            runOnUiThread(()->{
                try{startActivity(new Intent(Intent.ACTION_UNINSTALL_PACKAGE,Uri.fromParts("package",pkg,null)));}
                catch(Exception e){toast("تعذر فتح شاشة إزالة التطبيق في Android.");}
            });
            return response(merged(i),"إذا أكدت الإزالة في Android فستُحذف بيانات التطبيق المحلية.");
        }
        @JavascriptInterface public synchronized String open(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"");
            JSONObject m=metadata(i);String kind=appState(i,true).optString("kind");
            if(m==null||!"installed".equals(kind))return response(merged(i),"لا يمكن فتح التطبيق من المتجر حالياً.");
            Intent action=getPackageManager().getLaunchIntentForPackage(m.optString("package"));
            if(action!=null)runOnUiThread(()->{try{startActivity(action);}catch(Exception e){toast("تعذر فتح التطبيق.");}});
            return response(merged(i),"");
        }
        private boolean validIndex(int i){return i>=0&&i<catalog.apps.length()&&!catalog.url(i).isEmpty();}
        private String idKey(int i){return "id_"+catalog.transferKey(i);}
        private String nameKey(int i){return "file_"+catalog.transferKey(i);}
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
                    if(f==null||!f.isFile()||f.length()==0){removeTransfer(i);return object("idle",0,-1,"");}
                    // Validate the downloaded archive once; Android's installer independently verifies signing.
                    Boolean ok=validated.get(transferId);
                    if(ok==null) {
                        PackageInfo apk=archive(i);
                        ok=matches(apk,metadata(i))&&checksum(i,metadata(i));
                        validated.put(transferId,ok);
                    }
                    if(!ok)return object("failed",bytes,total,"تعذر التحقق من هوية ملف التطبيق أو توقيعه.");
                    return object("ready",f.length(),f.length(),"");
                }
            }catch(Exception ignored){return object("unknown",0,-1,"تعذر قراءة حالة التنزيل مؤقتاً.");}
            return object("failed",0,-1,"تعذر قراءة حالة التنزيل.");
        }

        @JavascriptInterface public synchronized String snapshot(){
            JSONObject result=new JSONObject();
            for(int i=0;i<catalog.apps.length();i++)if(validIndex(i))try{result.put(String.valueOf(i),merged(i));}catch(Exception ignored){}
            return result.toString();
        }
        @JavascriptInterface public synchronized String start(int i){
            if(!validIndex(i))return response(object("idle",0,-1,""),"لا يوجد APK لهذا التطبيق.");
            JSONObject now=merged(i);String state=now.optString("state");
            String kind=appState(i,true).optString("kind");
            if("conflict".equals(kind))return response(now,"توقيع النسخة المثبتة مختلف. لن نحذفها أو نثبت فوقها.");
            if("installed".equals(kind)||"installedNoLaunch".equals(kind))return response(now,"الإصدار المثبت مساوي للمتوفر أو أحدث منه.");
            if("running".equals(state)||"queued".equals(state)||"paused".equals(state)||"ready".equals(state)||"unknown".equals(state))return response(now,"");
            // Delete only a previously failed transfer belonging to this app, never a completed user file.
            if(id(i)>=0&&"failed".equals(state)){
                try{manager.remove(id(i));}catch(Exception ignored){}
                validated.remove(id(i));
                prefs.edit().remove(idKey(i)).remove(nameKey(i)).commit();
            }
            try{
                String base=URLUtil.guessFileName(catalog.url(i),null,MIME).replaceAll("[^a-zA-Z0-9._-]","_");
                if(!base.toLowerCase(Locale.ROOT).endsWith(".apk"))base="application.apk";
                String filename="bechir-"+i+"-"+System.currentTimeMillis()+"-"+base;
                DownloadManager.Request r=new DownloadManager.Request(Uri.parse(catalog.url(i)));
                r.setTitle(catalog.title(i));r.setDescription("BECHIR STORE");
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
            try{
                PackageInfo apk=archive(i);
                if(!matches(apk,metadata(i))||!checksum(i,metadata(i)))return response(now,"تعذر التحقق من هوية الملف وتوقيعه.");
                PackageInfo existing=installed(apk.packageName);
                if(existing!=null){
                    if(!signers(existing).equals(signers(apk)))return response(now,"توقيع النسخة المثبتة مختلف. لن نحذفها أو نثبت فوقها.");
                    if(code(apk)<=code(existing))return response(now,"الإصدار المثبت مساوي لهذا الملف أو أحدث منه.");
                }
            }catch(Exception e){return response(now,"تعذر فحص توافق التحديث؛ لن نبدأ التثبيت.");}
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

    @Override protected void onResume(){super.onResume();boboForeground=true;if(web!=null)web.evaluateJavascript("if(window.boboNativeVisibility)window.boboNativeVisibility(true)",null);if(transfers!=null)transfers.invalidateApps();}
    @Override protected void onPause(){boboForeground=false;boboVoiceSequence.incrementAndGet();stopBoboVoice();if(web!=null)web.evaluateJavascript("if(window.boboNativeVisibility)window.boboNativeVisibility(false)",null);super.onPause();}
    @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
    @Override protected void onDestroy(){startupReleased=true;startupHandler.removeCallbacks(startupFailsafe);boboVoiceSequence.incrementAndGet();stopBoboVoice();if(web!=null){web.removeJavascriptInterface("BechirVoice");web.removeJavascriptInterface("BechirDownloads");web.destroy();}super.onDestroy();}
}




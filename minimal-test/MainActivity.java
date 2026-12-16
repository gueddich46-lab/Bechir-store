package com.bechir.store;
import android.app.Activity;
import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebResourceRequest;
import android.widget.Toast;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import org.json.JSONArray;
import org.json.JSONObject;

public class MainActivity extends Activity {
 private WebView web;
 private DownloadManager manager;
 private SharedPreferences prefs;
 private JSONArray catalog;
 private final Handler handler=new Handler(Looper.getMainLooper());
 private static final String STORE="https://gueddich46-lab.github.io/Bechir-store/";
 private final Runnable tick=new Runnable(){public void run(){publish();handler.postDelayed(this,800);}};
 @Override public void onCreate(Bundle state){super.onCreate(state);
  getWindow().setStatusBarColor(Color.WHITE);getWindow().setNavigationBarColor(Color.WHITE);
  getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
  manager=(DownloadManager)getSystemService(Context.DOWNLOAD_SERVICE);
  prefs=getSharedPreferences("store_downloads_v1",MODE_PRIVATE);
  web=new WebView(this);web.setBackgroundColor(Color.WHITE);
  web.setOnApplyWindowInsetsListener((view,insets)->{
   if(Build.VERSION.SDK_INT>=30){android.graphics.Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());android.graphics.Insets ime=insets.getInsets(WindowInsets.Type.ime());view.setPadding(bars.left,bars.top,bars.right,Math.max(bars.bottom,ime.bottom));}
   else view.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
   return insets;
  });
  setContentView(web);web.requestApplyInsets();
  WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
  s.setSupportMultipleWindows(false);
  web.setWebChromeClient(new WebChromeClient());
  web.setWebViewClient(new WebViewClient(){
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){if(!r.isForMainFrame())return true;return route(r.getUrl());}
   @Override public boolean shouldOverrideUrlLoading(WebView v,String url){return route(Uri.parse(url));}
   @Override public void onPageFinished(WebView v,String url){publish();}
  });
  web.setDownloadListener((url,ua,disposition,mime,length)->{int i=find(url);if(i>=0)start(i);else toast("رابط تنزيل غير معتمد");});
  try{catalog=new JSONArray(read("downloads.json"));web.loadDataWithBaseURL(STORE,read("minimal-store.html"),"text/html","UTF-8",STORE);}
  catch(Exception e){toast("تعذر فتح المتجر التجريبي");}
 }
 private String read(String path)throws Exception{try(InputStream in=getAssets().open(path);ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);return new String(out.toByteArray(),StandardCharsets.UTF_8);}}
 private void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
 private JSONObject app(int i){return catalog==null?null:catalog.optJSONObject(i);}
 private int find(String url){if(catalog!=null)for(int i=0;i<catalog.length();i++)if(url.equals(app(i).optString("apk")))return i;return -1;}
 private String key(int i){return "id:"+app(i).optString("apk");}
 private long id(int i){return prefs.getLong(key(i),-1);}
 private boolean route(Uri uri){
  if("bechir-store-action".equals(uri.getScheme())){
   try{int i=Integer.parseInt(uri.getLastPathSegment());if(app(i)==null)return true;String a=uri.getHost();if("start".equals(a))start(i);else if("cancel".equals(a))cancel(i);else if("install".equals(a))install(i);}catch(Exception e){toast("تعذر تنفيذ الطلب");}return true;
  }
  int i=find(uri.toString());if(i>=0){start(i);return true;}
  if("https".equals(uri.getScheme())&&uri.toString().equals(STORE+"download.html")){try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}catch(Exception e){toast("تعذر فتح رابط المشاركة");}}
  return true;
 }
 private JSONObject readStatus(Cursor c)throws Exception{
  int st=c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));String status;
  switch(st){case DownloadManager.STATUS_PENDING:status="pending";break;case DownloadManager.STATUS_RUNNING:status="running";break;case DownloadManager.STATUS_PAUSED:status="paused";break;case DownloadManager.STATUS_SUCCESSFUL:status="success";break;default:status="failed";}
  return new JSONObject().put("state",status).put("done",Math.max(0,c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR)))).put("total",c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES)));
 }
 private JSONObject status(long downloadId){
  if(downloadId<0)return null;
  try(Cursor c=manager.query(new DownloadManager.Query().setFilterById(downloadId))){if(c!=null&&c.moveToFirst())return readStatus(c);}catch(Exception e){}
  try{return new JSONObject().put("state","failed").put("done",0).put("total",-1);}catch(Exception e){return null;}
 }
 private void start(int i){
  try{
   long existing=id(i);JSONObject st=status(existing);
   if(st!=null&&!"failed".equals(st.optString("state"))){publish();return;}
   if(existing>=0)manager.remove(existing);
   JSONObject a=app(i);Uri uri=Uri.parse(a.getString("apk"));
   if(!"https".equals(uri.getScheme()))throw new IllegalArgumentException("HTTPS required");
   String filename="BECHIR-"+i+"-"+System.currentTimeMillis()+".apk";
   DownloadManager.Request req=new DownloadManager.Request(uri);
   req.setTitle(a.getString("name"));req.setDescription("BECHIR STORE");req.setMimeType("application/vnd.android.package-archive");
   req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
   req.setDestinationInExternalFilesDir(this,Environment.DIRECTORY_DOWNLOADS,filename);
   long downloadId=manager.enqueue(req);prefs.edit().putLong(key(i),downloadId).apply();publish();
  }catch(Exception e){toast("تعذر بدء التنزيل");publish();}
 }
 private void cancel(int i){try{long d=id(i);if(d>=0){JSONObject st=status(d);if(st!=null&&"success".equals(st.optString("state")))return;manager.remove(d);}prefs.edit().remove(key(i)).apply();publish();}catch(Exception e){toast("تعذر إلغاء التنزيل");}}
 private void install(int i){
  try{long d=id(i);JSONObject st=status(d);if(st==null||!"success".equals(st.optString("state"))){toast("لم يكتمل التنزيل");return;}
   if(Build.VERSION.SDK_INT>=26&&!getPackageManager().canRequestPackageInstalls()){
    toast("اسمح لمتجر بشير بتثبيت التطبيقات، ثم اضغط تثبيت مجددًا");
    startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));return;
   }
   Uri apk=manager.getUriForDownloadedFile(d);if(apk==null){prefs.edit().remove(key(i)).apply();publish();toast("الملف غير موجود، أعد التنزيل");return;}
   Intent intent=new Intent(Intent.ACTION_VIEW);intent.setDataAndType(apk,"application/vnd.android.package-archive");intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);startActivity(intent);
  }catch(Exception e){toast("تعذر فتح مثبت أندرويد");}
 }
 private void publish(){
  if(web==null||catalog==null||isFinishing())return;
  JSONObject result=new JSONObject();
  for(int i=0;i<catalog.length();i++){long d=id(i);if(d<0)continue;JSONObject s=status(d);if(s!=null)try{result.put(Integer.toString(i),s);}catch(Exception e){}}
  web.evaluateJavascript("if(window.storeDownloadUpdate)window.storeDownloadUpdate("+result.toString()+");",null);
 }
 @Override protected void onResume(){super.onResume();handler.removeCallbacks(tick);handler.post(tick);}
 @Override protected void onPause(){handler.removeCallbacks(tick);super.onPause();}
 @Override protected void onDestroy(){handler.removeCallbacksAndMessages(null);if(web!=null)web.destroy();super.onDestroy();}
}

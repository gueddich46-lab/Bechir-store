package com.bechir.mushaf;
import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebSettings;
import android.webkit.WebResourceRequest;
import android.content.Intent;
import android.net.Uri;
import android.graphics.Color;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceResponse;
import java.io.*;
import java.net.*;
import java.util.concurrent.*;
public class MainActivity extends Activity {
 WebView web;
 private final ExecutorService downloads=Executors.newSingleThreadExecutor();
 private volatile boolean downloading=false;
 private File audioDir;
 private static final String AUDIO_HOST="bechir-audio.local";
 private File audioFile(int surah,int ayah){return new File(audioDir,String.format(java.util.Locale.US,"%03d%03d.mp3",surah,ayah));}
 private static final int[] COUNTS={7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6};
 private boolean valid(int s,int a){return s>=1&&s<=114&&a>=1&&a<=COUNTS[s-1];}
 private void js(String code){runOnUiThread(()->{if(!isDestroyed()&&web!=null)web.evaluateJavascript(code,null);});}
 public class AudioBridge {
  @JavascriptInterface public boolean has(int s,int a){return valid(s,a)&&audioFile(s,a).length()>1024;}
  @JavascriptInterface public boolean busy(){return downloading;}
  @JavascriptInterface public void downloadSurah(int s,int count){
   if(s<1||s>114||count!=COUNTS[s-1]||downloading)return;
   downloading=true;
   downloads.execute(()->{
    int done=0;
    try{
     for(int a=1;a<=count;a++){
      File dest=audioFile(s,a);
      if(dest.length()<1024){
       File tmp=new File(audioDir,dest.getName()+".part");
       URL url=new URL("https://everyayah.com/data/Husary_128kbps/"+String.format(java.util.Locale.US,"%03d%03d.mp3",s,a));
       HttpURLConnection con=(HttpURLConnection)url.openConnection();
       con.setInstanceFollowRedirects(false);con.setConnectTimeout(20000);con.setReadTimeout(40000);
       try{
        if(con.getResponseCode()!=200)throw new IOException("HTTP "+con.getResponseCode());
        String type=con.getContentType();if(type!=null&&!type.startsWith("audio/")&&!type.startsWith("application/octet-stream"))throw new IOException("Invalid audio content type");
        try(InputStream in=con.getInputStream();OutputStream out=new FileOutputStream(tmp)){
         byte[] buffer=new byte[16384];int n;long bytes=0;while((n=in.read(buffer))!=-1){if(Thread.currentThread().isInterrupted()||(bytes+=n)>32L*1024*1024)throw new IOException("Audio download interrupted or too large");out.write(buffer,0,n);}
        }
        if(tmp.length()<1024||!tmp.renameTo(dest))throw new IOException("Audio save failed");
       }finally{con.disconnect();tmp.delete();}
      }
      done++;
      js("window.audioDownloadProgress&&window.audioDownloadProgress("+s+","+done+","+count+",'')");
     }
    }catch(Exception e){
     String msg=org.json.JSONObject.quote(e.getMessage()==null?"تعذر التنزيل":e.getMessage());
     js("window.audioDownloadProgress&&window.audioDownloadProgress("+s+","+done+","+count+","+msg+")");
    }finally{downloading=false;}
   });
  }
 }

 @Override public void onCreate(Bundle b) {
 super.onCreate(b);
 getWindow().setStatusBarColor(Color.rgb(8,34,29));
 getWindow().setNavigationBarColor(Color.rgb(8,34,29));
 getWindow().getDecorView().setSystemUiVisibility(0);
 audioDir=new File(getFilesDir(),"husary-audio");audioDir.mkdirs();
 web=new WebView(this);setContentView(web);
 web.addJavascriptInterface(new AudioBridge(),"BechirAudio");
 WebSettings settings=web.getSettings();settings.setJavaScriptEnabled(true);settings.setDomStorageEnabled(true);settings.setAllowFileAccess(true);settings.setCacheMode(WebSettings.LOAD_DEFAULT);settings.setMediaPlaybackRequiresUserGesture(false);
 web.setWebChromeClient(new WebChromeClient());
 web.setWebViewClient(new WebViewClient(){
  @Override public WebResourceResponse shouldInterceptRequest(WebView view,WebResourceRequest request){
   Uri uri=request.getUrl();
   if("https".equals(uri.getScheme())&&AUDIO_HOST.equals(uri.getHost())){
    try{
     String name=uri.getLastPathSegment();
     if(name==null||!name.matches("[0-9]{6}\\.mp3"))return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
     File file=new File(audioDir,name);
     if(file.length()>1024)return new WebResourceResponse("audio/mpeg",null,new FileInputStream(file));
    }catch(Exception ignored){}
    return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
   }
   return null;
  }@Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request){Uri uri=request.getUrl();if("file:///android_asset/index.html".equals(uri.toString()))return false;if("https".equals(uri.getScheme())||"http".equals(uri.getScheme())){try{startActivity(new Intent(Intent.ACTION_VIEW,uri));}catch(android.content.ActivityNotFoundException ignored){}}return true;}});
 web.loadUrl("file:///android_asset/index.html");
 }
 @Override protected void onDestroy(){downloads.shutdownNow();web.destroy();super.onDestroy();}
 @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
}
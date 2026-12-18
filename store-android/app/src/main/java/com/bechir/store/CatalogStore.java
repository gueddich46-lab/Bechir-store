package com.bechir.store;
import android.content.Context;
import android.net.Uri;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
/** HTTPS catalog data only; no remote HTML/JS is ever loaded into the WebView. */
final class CatalogStore {
    private static final int MAX=4*1024*1024;
    private static final String ENDPOINT="https://raw.githubusercontent.com/gueddich46-lab/Bechir-store/refs/heads/store-v10-platform/catalog/catalog-v1.json";
    private final Context context;
    final JSONArray originalApps;
    final JSONObject originalMetadata;
    JSONArray apps;
    JSONObject meta;
    int revision=0;
    CatalogStore(Context context){
        this.context=context;
        JSONArray a=new JSONArray();JSONObject m=new JSONObject();
        try{
            String h=read(context.getAssets().open("index.html"));
            int i=h.indexOf("const apps=");if(i>=0)a=(JSONArray)new JSONTokener(h.substring(i+11)).nextValue();
            m=new JSONObject(read(context.getAssets().open("catalog-meta.json")));
        }catch(Exception ignored){}
        originalApps=a;originalMetadata=m;apps=a;meta=m;
        try{JSONObject saved=new JSONObject(read(new FileInputStream(new File(context.getFilesDir(),"catalog-v1.json"))));apply(saved,false);}catch(Exception ignored){}
    }
    private static String read(InputStream input)throws IOException{
        try(InputStream in=input;ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1){if(out.size()+n>MAX)throw new IOException("catalog too large");out.write(b,0,n);}
            return out.toString("UTF-8");
        }
    }
    JSONObject fetch()throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL(ENDPOINT).openConnection();
        c.setConnectTimeout(7000);c.setReadTimeout(10000);c.setInstanceFollowRedirects(false);c.setUseCaches(false);
        c.setRequestProperty("Accept","application/json");
        try{if(c.getResponseCode()!=200)throw new IOException("Catalog unavailable");return new JSONObject(read(c.getInputStream()));}finally{c.disconnect();}
    }
    String url(int i){JSONObject a=apps.optJSONObject(i);return a==null||a.optBoolean("archived")?"":a.optString("apk");}
    String title(int i){JSONObject a=apps.optJSONObject(i);return a==null?"":a.optString("name");}
    JSONObject metadata(int i){return meta.optJSONObject(String.valueOf(i));}
    static boolean allowed(String s){
        try{
            Uri u=Uri.parse(s);String h=u.getHost(),p=u.getPath();
            if(!"https".equals(u.getScheme())||u.getUserInfo()!=null||u.getPort()!=-1||u.getQuery()!=null||u.getFragment()!=null||p==null||!p.toLowerCase(Locale.ROOT).endsWith(".apk"))return false;
            if("gueddich46-lab.github.io".equals(h))return p.startsWith("/Bechir-store/downloads/");
            if("raw.githubusercontent.com".equals(h))return p.startsWith("/gueddich46-lab/");
            return "github.com".equals(h)&&p.startsWith("/gueddich46-lab/")&&p.contains("/releases/download/");
        }catch(Exception e){return false;}
    }
    private static boolean image(String v){return v.length()<=600000&&v.matches("data:image/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+");}
    private static TreeSet<String> signers(JSONObject m){
        TreeSet<String> s=new TreeSet<>();JSONArray a=m==null?null:m.optJSONArray("signers");
        if(a!=null)for(int i=0;i<a.length();i++){String h=a.optString(i);if(!h.matches("[a-f0-9]{64}"))return new TreeSet<>();s.add(h);}return s;
    }
    private static boolean realMetadata(JSONObject m){
        return m!=null&&m.optString("package").matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+")&&m.optLong("code",0)>0&&!signers(m).isEmpty();
    }
    private static boolean hasHash(JSONObject m){return m!=null&&m.optString("sha256").matches("[a-f0-9]{64}");}
    boolean isNew(JSONObject candidate){return candidate.optInt("revision",-1)>revision;}
    boolean validate(JSONObject c)throws Exception{
        if(c.optInt("schema")!=1||c.optInt("revision",-1)<=revision||c.optInt("revision")>1000000)return false;
        JSONArray incoming=c.optJSONArray("apps");JSONObject md=c.optJSONObject("metadata");
        if(incoming==null||md==null||incoming.length()<apps.length()||incoming.length()>128)return false;
        HashSet<String> keys=new HashSet<>(),packages=new HashSet<>();
        for(int i=0;i<incoming.length();i++){
            JSONObject a=incoming.optJSONObject(i);if(a==null)return false;
            String k=a.optString("key");if(!k.matches("[a-z0-9-]{1,64}")||!keys.add(k))return false;
            JSONObject before=apps.optJSONObject(i);JSONObject old=metadata(i),now=md.optJSONObject(String.valueOf(i));
            if(before!=null&&(!k.equals(before.optString("key"))||(before.optBoolean("archived")&&!a.optBoolean("archived"))))return false;
            String url=a.optString("apk");
            if(a.optBoolean("archived")){if(!url.isEmpty()||now!=null)return false;continue;}
            if(a.optString("name").isEmpty()||a.optString("name").length()>100||a.optString("desc").length()>2400||a.optString("category").isEmpty()||a.optString("category").length()>80||a.optString("version").length()>100||!image(a.optString("icon")))return false;
            JSONArray pics=a.optJSONArray("screenshots");if(pics!=null){if(pics.length()>6)return false;for(int k2=0;k2<pics.length();k2++)if(!image(pics.optString(k2)))return false;}
            JSONArray changes=a.optJSONArray("changes");if(changes!=null){if(changes.length()>12)return false;for(int k2=0;k2<changes.length();k2++)if(changes.optString(k2).length()>500)return false;}
            if(url.isEmpty()){if(!a.optBoolean("previewOnly")||now!=null)return false;continue;}
            if(!allowed(url)||a.optBoolean("previewOnly"))return false;
            boolean changed=before==null||!url.equals(before.optString("apk"));
            if(now==null){if(changed||old!=null)return false;continue;}
            if(!realMetadata(now)||!packages.add(now.optString("package")))return false;
            if(old!=null){
                if(!now.optString("package").equals(old.optString("package"))||!signers(old).equals(signers(now))||now.optLong("code")<old.optLong("code"))return false;
                if(now.optLong("code")>old.optLong("code"))changed=true;
                if(hasHash(old)&&!hasHash(now))return false;
            }else if(before==null||!url.equals(before.optString("apk")))changed=true;
            if(changed&&!hasHash(now))return false;
        }
        Iterator<String> names=md.keys();while(names.hasNext()){String k=names.next();int i=Integer.parseInt(k);if(i<0||i>=incoming.length()||!k.equals(String.valueOf(i)))return false;}
        return true;
    }
    boolean apply(JSONObject c,boolean persist)throws Exception{
        if(!validate(c))return false;
        if(persist){
            File target=new File(context.getFilesDir(),"catalog-v1.json"),tmp=new File(context.getFilesDir(),"catalog-v1.tmp");
            try(FileOutputStream out=new FileOutputStream(tmp)){out.write(c.toString().getBytes(StandardCharsets.UTF_8));out.getFD().sync();}
            if(!tmp.renameTo(target))throw new IOException("Catalog cache write failed");
        }
        apps=c.getJSONArray("apps");meta=c.getJSONObject("metadata");revision=c.getInt("revision");return true;
    }
    String transferKey(int i){
        JSONObject original=originalApps.optJSONObject(i), initial=originalMetadata.optJSONObject(String.valueOf(i)), current=metadata(i);
        // Slots added after the original 2.0 catalog keep their URL/version/hash-based key
        // even when they are subsequently bundled, preserving existing download state.
        if(i<17&&original!=null&&url(i).equals(original.optString("apk"))&&(initial==null?current==null:current!=null&&initial.optLong("code")==current.optLong("code")))return String.valueOf(i);
        // Stable slot+URL+version, no old transfer reused for a changed download.
        try{
            byte[] hash=java.security.MessageDigest.getInstance("SHA-256").digest((url(i)+"|"+(current==null?0:current.optLong("code"))+"|"+(current==null?"":current.optString("sha256"))).getBytes(StandardCharsets.UTF_8));
            StringBuilder h=new StringBuilder();for(byte b:hash)h.append(String.format(Locale.ROOT,"%02x",b&255));return i+"_"+h;
        }catch(Exception e){return i+"_unavailable";}
    }
}

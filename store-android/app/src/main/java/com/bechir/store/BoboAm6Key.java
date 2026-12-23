package com.bechir.store;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.text.Normalizer;
final class BoboAm6Key {
    private BoboAm6Key() {}
    static String forText(String text) {
        String normalized=Normalizer.normalize(text,Normalizer.Form.NFC)
                .replaceAll("[\\u064b-\\u065f\\u0670]","").trim();
        try {
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(normalized.getBytes(StandardCharsets.UTF_8));
            StringBuilder name=new StringBuilder("am6/");
            for(byte b:digest){int n=b&255;name.append("0123456789abcdef".charAt(n>>>4));name.append("0123456789abcdef".charAt(n&15));}
            return name.append(".ogg").toString();
        }catch(java.security.NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
    }
}

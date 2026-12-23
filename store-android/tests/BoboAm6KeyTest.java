package com.bechir.store;
final class BoboAm6KeyTest {
    static void expect(boolean ok){if(!ok)throw new AssertionError();}
    public static void main(String... args){
        String a=BoboAm6Key.forText("أَهْلًا بِكَ، أَنَا بُوبُو.");
        expect(a.equals(BoboAm6Key.forText("أهلا بك، أنا بوبو.")));
        expect(a.matches("am6/[0-9a-f]{64}\\.ogg"));
        expect(!a.equals(BoboAm6Key.forText("تعذر التنزيل.")));
        expect(BoboAm6Key.forText("../../private/file").matches("am6/[0-9a-f]{64}\\.ogg"));
        System.out.println("PASS AM6 normalized marks and safe deterministic lookup keys");
    }
}

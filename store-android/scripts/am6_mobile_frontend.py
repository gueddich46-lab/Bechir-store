"""AM6 original Arabic frontend with local native ONNX CATT inference."""
import json, re
from tiny_voca_ar import arabic_frontend as af
from tiny_voca_ar.text import phonemize
from tiny_voca_ar.numbers import expand_numbers
from catt_tashkeel.tokenizer import TashkeelTokenizer
from catt_tashkeel.utils import remove_non_arabic
tok=TashkeelTokenizer()

# Written vowels are authoritative. CATT only fills missing marks.
_ARABIC_LETTER = re.compile(r'[\u0621-\u063a\u0641-\u064a][\u064b-\u065f\u0670]*')
_VOWELS = '\u064b\u064c\u064d\u064e\u064f\u0650\u0652'
def preserve_written_marks(source, predicted):
    src = list(_ARABIC_LETTER.finditer(source))
    dst = list(_ARABIC_LETTER.finditer(predicted))
    if not any(set(m.group()[1:]) & set(_VOWELS+'\u0651\u0670') for m in src):
        return predicted
    if [m.group()[0] for m in src] != [m.group()[0] for m in dst]:
        return predicted
    for a,b in reversed(list(zip(src,dst))):
        original=a.group()[1:]
        marks=b.group()[1:]
        explicit_vowels=''.join(c for c in original if c in _VOWELS)
        if explicit_vowels:
            marks=''.join(c for c in marks if c not in _VOWELS)+explicit_vowels
        if '\u0651' in original and '\u0651' not in marks:
            if not explicit_vowels:
                marks=marks.replace('\u0652','')
            marks='\u0651'+marks
        if '\u0670' in original and '\u0670' not in marks:
            marks+='\u0670'
        # The pronunciation frontend expects shadda before the vowel.
        if '\u0651' in marks:
            marks='\u0651'+marks.replace('\u0651','')
        predicted=predicted[:b.start()]+b.group()[0]+marks+predicted[b.end():]
    return predicted

# Preserve the previous public helper used by the regression tests.
preserve_shadda = preserve_written_marks

def prepare(text, bridge, maximum):
    maximum=int(maximum)
    text=expand_numbers(str(text))
    def diacritize(phrases, batch_size=32):
        result=[]
        for p in phrases:
            if not p.strip():
                result.append('')
                continue
            pairs=tok.split_tashkeel_from_text(remove_non_arabic(p),test_match=False)
            ids=[tok.letters_map[c] for c,_ in pairs]
            predicted=json.loads(str(bridge.predict(json.dumps(ids))))
            if len(ids)!=len(predicted):
                raise ValueError('CATT length mismatch')
            result.append(preserve_written_marks(p,tok.decode([ids],[predicted])[0]))
        return result
    af.diacritize=diacritize
    chunks=[]
    for phrase in re.split(r'(?<=[.!?؟،؛…])\s*|\n+',text):
        words=phrase.split()
        current=''
        for word in words:
            if len(word)>80: raise ValueError('كلمة طويلة جدًا')
            if current and len(current)+len(word)+1>80:
                chunks.append(current)
                current=word
            else: current=(current+' '+word).strip()
        if current:chunks.append(current)
    rows=[]
    def add(chunk):
        if not re.search(r'[\u0621-\u063a\u0641-\u064a]',chunk):
            return
        phones=phonemize(chunk)
        if len(phones)>maximum:
            words=chunk.split()
            if len(words)<2: raise ValueError('النص طويل على المحرك')
            mid=len(words)//2
            add(' '.join(words[:mid]));add(' '.join(words[mid:]))
        else:rows.append({'tokens':list(phones.ids),'stress':list(phones.stress)})
    for c in chunks:add(c)
    if not rows:raise ValueError('اكتب نصًا عربيًا واضحًا')
    return json.dumps(rows)

"""Stage 5: turn corrected pieces into short, timed, speaker-coloured captions."""

import math
import re

from ..languages import LanguageProfile
from ..models import GUEST, HOST, VOICEOVER, Caption, Word

# Who speaks inside [brackets] of a line tagged with this speaker
OTHER_SPEAKER = {HOST: GUEST, GUEST: HOST, VOICEOVER: VOICEOVER}

DROP_MAX_WORDS = 2                      # bracketed text this short is an interjection: dropped
PHRASE_END = re.compile(r"[,?!।.…]$")   # a word that ends a phrase


def words_from_text(speaker, text, drop_max_words=DROP_MAX_WORDS):
    """'A b [c d e] f' said by H -> words with a speaker each. Text in [brackets] is
    the OTHER speaker; if it is only a word or two, it is dropped."""
    words = []
    for m in re.finditer(r"\[([^\]]*)\]|([^\[\]]+)", text):
        if m.group(1) is not None:
            parts = m.group(1).split()
            who = OTHER_SPEAKER.get(speaker, speaker)
            if len(parts) <= drop_max_words:
                continue
        else:
            parts = m.group(2).split()
            who = speaker
        words += [Word(text=p, speaker=who) for p in parts]
    return words


def even_split(words, max_words):
    """Cut a list of words into the fewest chunks of at most max_words, as equal as
    possible: 6 words -> 3+3, 7 words -> 4+3 (never 5+1 or 5+2)."""
    n = len(words)
    parts = max(1, math.ceil(n / max_words))
    base, extra = divmod(n, parts)           # the first `extra` chunks get one more word
    chunks, i = [], 0
    for k in range(parts):
        size = base + (1 if k < extra else 0)
        chunks.append(words[i:i + size])
        i += size
    return chunks


def split_words(words, max_words):
    """Cut words into caption-sized chunks, each with ONE speaker and at most max_words.
    1. a speaker change always starts a new run;
    2. inside a run, phrases end after a comma / question mark (from 2 words on);
    3. a lonely last word joins the previous phrase if that still fits;
    4. a phrase longer than max_words is cut into equal parts."""
    runs, cur = [], []
    for w in words:
        if cur and w.speaker != cur[-1].speaker:
            runs.append(cur)
            cur = []
        cur.append(w)
    if cur:
        runs.append(cur)

    chunks = []
    for run in runs:
        phrases, cur = [], []
        for w in run:
            cur.append(w)
            if PHRASE_END.search(w.text) and len(cur) >= 2:
                phrases.append(cur)
                cur = []
        if cur:
            if phrases and len(cur) == 1 and len(phrases[-1]) + 1 <= max_words:
                phrases[-1].extend(cur)
            else:
                phrases.append(cur)
        for phrase in phrases:
            chunks += even_split(phrase, max_words)
    return chunks


def chunk_times(chunks, start, end):
    """(start, end) for every chunk. Uses real word times when every word has them,
    otherwise shares start..end between the chunks by letter count."""
    if all(w.start is not None and w.end is not None for c in chunks for w in c):
        return [(c[0].start, c[-1].end) for c in chunks]
    weights = [sum(len(w.text) + 1 for w in c) for c in chunks]
    total = sum(weights)
    times, t = [], start
    for wt in weights:
        dur = (end - start) * wt / total
        times.append((t, t + dur))
        t += dur
    times[-1] = (times[-1][0], end)          # no rounding drift at the end
    return times


def merge_short(chunks, start, end, min_dur, max_words=None):
    """Merge chunks shorter than min_dur into a neighbour spoken by the SAME person,
    but only if the result still has at most max_words words (when given).
    If no neighbour qualifies the chunk stays short."""
    chunks = [list(c) for c in chunks]
    while len(chunks) > 1:
        times = chunk_times(chunks, start, end)
        merged = False
        for j, (s, e) in enumerate(times):
            if e - s >= min_dur:
                continue
            ok = [k for k in (j - 1, j + 1)
                  if 0 <= k < len(chunks)
                  and chunks[k][0].speaker == chunks[j][0].speaker
                  and (max_words is None or len(chunks[k]) + len(chunks[j]) <= max_words)]
            if not ok:
                continue
            # prefer the shorter neighbour, so merged captions stay balanced
            k = min(ok, key=lambda x: len(chunks[x]))
            a, b = sorted((j, k))
            chunks[a] = chunks[a] + chunks[b]
            del chunks[b]
            merged = True
            break                            # indexes shifted: rescan from the start
        if not merged:
            break
    return chunks


def build_piece_captions(piece, max_words, min_dur):
    words = words_from_text(piece.speaker, piece.text)
    chunks = merge_short(split_words(words, max_words), piece.start, piece.end, min_dur, max_words)
    if not chunks:
        return []
    times = chunk_times(chunks, piece.start, piece.end)
    return [Caption(start=s, end=e, words=c) for c, (s, e) in zip(chunks, times)]


def build_captions(pieces, profile: LanguageProfile):
    captions = []
    for piece in pieces:
        captions += build_piece_captions(piece, profile.max_words, profile.min_caption_s)
    return captions
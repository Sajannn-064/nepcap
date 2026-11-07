"""Stage 5: turn corrected pieces into short, timed, speaker-coloured captions."""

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


def split_words(words, max_words):
    """Cut a list of words into caption-sized chunks. A new chunk starts when the
    speaker changes, at max_words, and (from 2 words on) after a comma / question mark."""
    chunks, cur = [], []
    for w in words:
        if cur and w.speaker != cur[-1].speaker:
            chunks.append(cur)
            cur = []
        cur.append(w)
        if len(cur) >= max_words or (PHRASE_END.search(w.text) and len(cur) >= 2):
            chunks.append(cur)
            cur = []
    if cur:
        # a lonely last word joins the previous chunk, but only if the same person says it
        if chunks and len(cur) == 1 and chunks[-1][-1].speaker == cur[0].speaker:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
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


def merge_short(chunks, start, end, min_dur):
    """Merge chunks shorter than min_dur into a neighbour spoken by the SAME person.
    If there is no such neighbour the chunk stays short (never mix two speakers)."""
    chunks = [list(c) for c in chunks]
    while len(chunks) > 1:
        times = chunk_times(chunks, start, end)
        merged = False
        for j, (s, e) in enumerate(times):
            if e - s >= min_dur:
                continue
            same = [k for k in (j - 1, j + 1)
                    if 0 <= k < len(chunks) and chunks[k][0].speaker == chunks[j][0].speaker]
            if not same:
                continue
            a, b = sorted((j, same[0]))
            chunks[a] = chunks[a] + chunks[b]
            del chunks[b]
            merged = True
            break                            # indexes shifted: rescan from the start
        if not merged:
            break
    return chunks


def build_piece_captions(piece, max_words, min_dur):
    words = words_from_text(piece.speaker, piece.text)
    chunks = merge_short(split_words(words, max_words), piece.start, piece.end, min_dur)
    if not chunks:
        return []
    times = chunk_times(chunks, piece.start, piece.end)
    return [Caption(start=s, end=e, words=c) for c, (s, e) in zip(chunks, times)]


def build_captions(pieces, profile: LanguageProfile):
    captions = []
    for piece in pieces:
        captions += build_piece_captions(piece, profile.max_words, profile.min_caption_s)
    return captions
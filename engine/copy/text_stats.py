import re
import math
from dataclasses import dataclass
from typing import List, Dict, Tuple


@dataclass
class TextStats:
    word_count: int
    sentence_count: int
    avg_sentence_length: float
    burstiness: float  # Coefficient of variation: std_dev / mean
    em_dash_count: int
    em_dash_rate_per_1k: float  # em dashes per 1,000 words
    trigram_repetition_rate: float  # ratio of non-unique trigrams
    sentences: List[str]


def compute_text_stats(text: str) -> TextStats:
    """
    Computes linguistic and structural sentence statistics:
    - Average sentence length
    - Burstiness (coefficient of variation of sentence lengths in words)
    - Em dash density (count per 1,000 words)
    - Trigram repetition rate
    """
    if not text or not text.strip():
        return TextStats(
            word_count=0,
            sentence_count=0,
            avg_sentence_length=0.0,
            burstiness=0.5,
            em_dash_count=0,
            em_dash_rate_per_1k=0.0,
            trigram_repetition_rate=0.0,
            sentences=[]
        )

    # Strip code blocks and inline code spans before calculating prose statistics
    prose = re.sub(r"```[\s\S]*?```", "", text)
    prose = re.sub(r"`[^`]*`", "", prose)

    # 1. Em dash counting (unicode '—', '–', or prose double dash between words, not CLI flags like --flag)
    # Matches: "word — word", "word – word", "word -- word", "word--word"
    em_dashes = len(re.findall(r"(?:[—–]|(?<=[a-zA-Z0-9,;])\s*--\s*(?=[a-zA-Z0-9]))", prose))

    # 2. Split into sentences (simple punctuation boundaries . ! ?)
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if s.strip()]
    cleaned_sentences = [s for s in raw_sentences if len(re.findall(r"\w+", s)) >= 2]

    # 3. Tokenize words
    words = re.findall(r"\b[a-zA-Z'-]+\b", prose)
    word_count = len(words)

    if word_count == 0:
        return TextStats(
            word_count=0,
            sentence_count=0,
            avg_sentence_length=0.0,
            burstiness=0.5,
            em_dash_count=em_dashes,
            em_dash_rate_per_1k=0.0,
            trigram_repetition_rate=0.0,
            sentences=[]
        )

    em_dash_rate_per_1k = (em_dashes / word_count) * 1000.0

    sentence_count = len(cleaned_sentences)
    if sentence_count < 2:
        avg_len = float(word_count)
        burstiness = 0.5
    else:
        sentence_lengths = [len(re.findall(r"\b[a-zA-Z'-]+\b", s)) for s in cleaned_sentences]
        avg_len = sum(sentence_lengths) / sentence_count
        variance = sum((l - avg_len) ** 2 for l in sentence_lengths) / (sentence_count - 1)
        std_dev = math.sqrt(variance)
        burstiness = (std_dev / avg_len) if avg_len > 0 else 0.5

    # 4. Trigram repetition rate
    trigram_repetition = 0.0
    if len(words) >= 6:
        trigrams = [tuple(words[i:i + 3]) for i in range(len(words) - 2)]
        unique_trigrams = len(set(trigrams))
        total_trigrams = len(trigrams)
        if total_trigrams > 0:
            trigram_repetition = 1.0 - (unique_trigrams / total_trigrams)

    return TextStats(
        word_count=word_count,
        sentence_count=sentence_count,
        avg_sentence_length=round(avg_len, 2),
        burstiness=round(burstiness, 3),
        em_dash_count=em_dashes,
        em_dash_rate_per_1k=round(em_dash_rate_per_1k, 2),
        trigram_repetition_rate=round(trigram_repetition, 3),
        sentences=cleaned_sentences
    )

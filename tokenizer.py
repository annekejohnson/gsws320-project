from collections import Counter
import re

def buildVocabulary(texts, max_words=10000):

    word_counts = Counter()

    for text in texts:
        words = re.findall(r"\b\w+\b", text.lower())
        word_counts.update(words)

    # Reserve 0 for padding and 1 for unknown words
    vocabulary = {
        "<PAD>": 0,
        "<UNK>": 1
    }

    for word, count in word_counts.most_common(max_words - 2):
        vocabulary[word] = len(vocabulary)

    return vocabulary
"""Multinomial Naive Bayes with Laplace smoothing, uniform prior."""
import math
import re
from collections import Counter

LABELS = ('book', 'change', 'price')
FEATURES = {'baseline': [], 'stable': [3], 'candidate': [3, 4]}


def check(text):
    if (not isinstance(text, str) or len(text) > 500 or
            not re.search('[а-яёА-ЯЁ]', text) or re.search(r'[<>\x00-\x1f]', text)):
        raise ValueError('Нужно сообщение на русском до 500 символов без разметки и управляющих знаков')
    return text


def tokens(text, version):
    for word in re.findall('[а-я]+', check(text).lower().replace('ё', 'е')):
        if not FEATURES[version]:
            yield word
        for n in FEATURES[version]:
            for i in range(len(word) - n + 1):
                yield word[i:i+n]


def train(rows, version):
    counts = {label: Counter() for label in LABELS}
    for row in rows:
        counts[row['label']].update(tokens(row['text'], version))
    vocab = sorted(set().union(*counts.values()))
    weights = {}
    for label, counter in counts.items():
        total = sum(counter.values()) + len(vocab)
        weights[label] = {w: math.log((counter[w]+1)/total) for w in vocab}
    return {'version': version, 'weights': weights}


def predict(model, text):
    features = list(tokens(text, model['version']))
    scores = {k: sum(w.get(t, 0) for t in features) for k, w in model['weights'].items()}
    top = max(scores.values())
    winners = [k for k in scores if scores[k] == top]
    return winners[0] if len(winners) == 1 else 'review'

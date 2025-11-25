#!/usr/bin/env python3
"""
Austen Text Analysis Script

Analyzes Jane Austen's novels for:
- Word frequencies
- Character/name mentions
- Themes and topics
- Cross-novel comparisons

Outputs JSON data for web visualization.
"""

import os
import re
import json
import string
from collections import Counter, defaultdict
from pathlib import Path

import nltk
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer

from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation
import numpy as np
from tqdm import tqdm

# Try to import spacy (optional)
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False

# Download required NLTK data
def setup_nltk():
    """Download required NLTK resources."""
    resources = ['punkt', 'stopwords', 'wordnet', 'averaged_perceptron_tagger', 'punkt_tab', 'maxent_ne_chunker', 'words']
    for resource in resources:
        try:
            nltk.download(resource, quiet=True)
        except:
            pass

# Novel metadata
NOVELS = {
    'emma': {
        'file': 'emma.txt',
        'title': 'Emma',
        'year': 1815
    },
    'mansfield': {
        'file': 'mansfield.txt',
        'title': 'Mansfield Park',
        'year': 1814
    },
    'northanger': {
        'file': 'northanger abbey.txt',
        'title': 'Northanger Abbey',
        'year': 1817
    },
    'persuasion': {
        'file': 'persuasion.txt',
        'title': 'Persuasion',
        'year': 1817
    },
    'pride': {
        'file': 'pride and prejudice.txt',
        'title': 'Pride and Prejudice',
        'year': 1813
    },
    'sense': {
        'file': 'sense and sensibility.txt',
        'title': 'Sense and Sensibility',
        'year': 1811
    }
}

# Common character names across Austen novels (for validation)
KNOWN_CHARACTERS = {
    'emma': ['Emma', 'Woodhouse', 'Knightley', 'Harriet', 'Smith', 'Churchill',
             'Frank', 'Fairfax', 'Jane', 'Elton', 'Weston', 'Bates', 'Martin'],
    'mansfield': ['Fanny', 'Price', 'Edmund', 'Bertram', 'Crawford', 'Mary',
                  'Henry', 'Norris', 'Rushworth', 'Yates', 'Grant'],
    'northanger': ['Catherine', 'Morland', 'Tilney', 'Henry', 'Eleanor',
                   'Thorpe', 'Isabella', 'James', 'Allen', 'Frederick'],
    'persuasion': ['Anne', 'Elliot', 'Wentworth', 'Frederick', 'Russell',
                   'Musgrove', 'Charles', 'Mary', 'Benwick', 'Clay', 'Walter'],
    'pride': ['Elizabeth', 'Bennet', 'Darcy', 'Jane', 'Bingley', 'Wickham',
              'Lydia', 'Collins', 'Charlotte', 'Lucas', 'Gardiner', 'Fitzwilliam'],
    'sense': ['Elinor', 'Marianne', 'Dashwood', 'Edward', 'Ferrars', 'Willoughby',
              'Brandon', 'Lucy', 'Steele', 'Jennings', 'Palmer', 'Middleton']
}


class AustenAnalyzer:
    """Analyzes Jane Austen novels."""

    def __init__(self, base_path='.'):
        self.base_path = Path(base_path)
        self.novels = {}
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words('english'))

        # Add period-specific stopwords
        self.stop_words.update([
            'would', 'could', 'must', 'shall', 'should', 'might',
            'upon', 'much', 'every', 'though', 'yet', 'ever',
            'one', 'two', 'first', 'said', 'say', 'mr', 'mrs', 'miss'
        ])

        # Try to load spaCy model for NER (optional)
        self.nlp = None
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load('en_core_web_sm')
                print("Using spaCy for named entity recognition")
            except OSError:
                print("spaCy model not available, using NLTK-based name extraction")
        else:
            print("spaCy not installed, using NLTK-based name extraction")

    def load_novel(self, novel_key):
        """Load and preprocess a single novel."""
        file_path = self.base_path / NOVELS[novel_key]['file']

        with open(file_path, 'r', encoding='utf-8-sig') as f:
            text = f.read()

        # Remove Project Gutenberg header/footer
        text = self._remove_gutenberg_markup(text)

        return text

    def _remove_gutenberg_markup(self, text):
        """Remove Project Gutenberg header and footer."""
        # Find start of actual content
        start_markers = [
            'CHAPTER 1', 'CHAPTER I', 'Chapter 1', 'Chapter I',
            'VOLUME I', 'Volume I', 'VOLUME ONE'
        ]

        start_idx = 0
        for marker in start_markers:
            idx = text.find(marker)
            if idx != -1 and (start_idx == 0 or idx < start_idx):
                start_idx = idx

        # Find end of actual content
        end_markers = [
            '*** END OF THE PROJECT GUTENBERG',
            '*** END OF THIS PROJECT GUTENBERG',
            'End of the Project Gutenberg',
            'End of Project Gutenberg'
        ]

        end_idx = len(text)
        for marker in end_markers:
            idx = text.find(marker)
            if idx != -1:
                end_idx = idx
                break

        return text[start_idx:end_idx]

    def tokenize(self, text, remove_stopwords=True):
        """Tokenize text into words."""
        # Convert to lowercase and tokenize
        tokens = word_tokenize(text.lower())

        # Remove punctuation and numbers
        tokens = [t for t in tokens if t.isalpha()]

        # Remove stopwords if requested
        if remove_stopwords:
            tokens = [t for t in tokens if t not in self.stop_words]

        return tokens

    def get_word_frequencies(self, text, top_n=100):
        """Get word frequencies from text."""
        tokens = self.tokenize(text)
        freq = Counter(tokens)
        return freq.most_common(top_n)

    def extract_names(self, text, novel_key):
        """Extract character names using NER and known character lists."""
        names = Counter()

        # Use spaCy if available
        if self.nlp is not None:
            # Process text in chunks (spaCy has memory limits)
            chunk_size = 100000
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

            for chunk in chunks:
                doc = self.nlp(chunk)
                for ent in doc.ents:
                    if ent.label_ == 'PERSON':
                        # Clean and normalize name
                        name = ent.text.strip()
                        if len(name) > 1 and name[0].isupper():
                            names[name] += 1
        else:
            # Fallback: Use regex-based extraction for capitalized words
            # Look for patterns like "Mr. Darcy", "Miss Bennet", single capitalized names
            title_patterns = [
                r'\b(Mr\.?\s+[A-Z][a-z]+)',
                r'\b(Mrs\.?\s+[A-Z][a-z]+)',
                r'\b(Miss\s+[A-Z][a-z]+)',
                r'\b(Lady\s+[A-Z][a-z]+)',
                r'\b(Sir\s+[A-Z][a-z]+)',
                r'\b(Captain\s+[A-Z][a-z]+)',
                r'\b(Colonel\s+[A-Z][a-z]+)',
            ]

            for pattern in title_patterns:
                matches = re.findall(pattern, text)
                for match in matches:
                    names[match] += 1

            # Also find standalone capitalized words that might be names
            # (excluding sentence starters by looking for mid-sentence capitals)
            standalone_pattern = r'(?<=[a-z]\s)([A-Z][a-z]{2,})'
            standalone_matches = re.findall(standalone_pattern, text)
            for match in standalone_matches:
                if match not in self.stop_words and len(match) > 2:
                    names[match] += 1

        # Count known characters (this is reliable)
        known = KNOWN_CHARACTERS.get(novel_key, [])
        for name in known:
            pattern = r'\b' + re.escape(name) + r'\b'
            count = len(re.findall(pattern, text))
            if count > 0:
                names[name] = max(names.get(name, 0), count)

        # Filter out unlikely names (too short, numbers, etc.)
        filtered = {k: v for k, v in names.items()
                   if len(k) > 1 and v >= 3 and k[0].isupper()}

        return Counter(filtered).most_common(30)

    def get_distinctive_words(self, novel_texts, novel_key, top_n=20):
        """Find words distinctive to a particular novel using TF-IDF."""
        # Create corpus
        corpus = [novel_texts[k] for k in sorted(novel_texts.keys())]
        keys = sorted(novel_texts.keys())

        # Vectorize
        vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 1)
        )
        tfidf_matrix = vectorizer.fit_transform(corpus)

        # Get feature names
        feature_names = vectorizer.get_feature_names_out()

        # Get TF-IDF scores for target novel
        novel_idx = keys.index(novel_key)
        scores = tfidf_matrix[novel_idx].toarray().flatten()

        # Get top distinctive words
        top_indices = scores.argsort()[-top_n:][::-1]
        distinctive = [(feature_names[i], float(scores[i])) for i in top_indices]

        return distinctive

    def extract_topics(self, texts, n_topics=8, n_words=10):
        """Extract topics using LDA."""
        # Combine all texts
        corpus = list(texts.values())

        # Vectorize
        vectorizer = CountVectorizer(
            max_features=3000,
            stop_words='english',
            max_df=0.95,
            min_df=2
        )
        doc_term_matrix = vectorizer.fit_transform(corpus)

        # Fit LDA
        lda = LatentDirichletAllocation(
            n_components=n_topics,
            random_state=42,
            max_iter=20
        )
        lda.fit(doc_term_matrix)

        # Extract topics
        feature_names = vectorizer.get_feature_names_out()
        topics = []

        for topic_idx, topic in enumerate(lda.components_):
            top_words = [feature_names[i] for i in topic.argsort()[:-n_words-1:-1]]
            topics.append({
                'id': topic_idx,
                'words': top_words,
                'label': self._label_topic(top_words)
            })

        # Get topic distribution per novel
        topic_distributions = {}
        doc_topics = lda.transform(doc_term_matrix)

        for idx, key in enumerate(texts.keys()):
            topic_distributions[key] = [float(x) for x in doc_topics[idx]]

        return topics, topic_distributions

    def _label_topic(self, words):
        """Generate a human-readable label for a topic."""
        # Theme keywords mapping
        theme_indicators = {
            'love': ['love', 'heart', 'affection', 'attachment', 'feeling', 'feelings'],
            'marriage': ['marriage', 'marry', 'married', 'engagement', 'wedding', 'husband', 'wife'],
            'family': ['family', 'father', 'mother', 'sister', 'brother', 'daughter', 'son'],
            'society': ['society', 'company', 'party', 'ball', 'dinner', 'visit'],
            'money': ['money', 'fortune', 'income', 'thousand', 'pounds', 'property'],
            'character': ['character', 'manner', 'manners', 'behavior', 'conduct', 'temper'],
            'home': ['house', 'home', 'room', 'park', 'estate', 'cottage'],
            'emotion': ['happy', 'happiness', 'pleasure', 'pain', 'distress', 'joy']
        }

        for theme, indicators in theme_indicators.items():
            if any(word in words for word in indicators):
                return theme.title()

        return words[0].title()

    def analyze_all(self):
        """Run complete analysis on all novels."""
        print("Loading novels...")
        novel_texts = {}

        for key in tqdm(NOVELS.keys()):
            novel_texts[key] = self.load_novel(key)

        results = {
            'novels': {},
            'topics': [],
            'topic_distributions': {},
            'comparison': {}
        }

        # Analyze each novel
        print("\nAnalyzing individual novels...")
        for key in tqdm(NOVELS.keys()):
            text = novel_texts[key]

            results['novels'][key] = {
                'metadata': NOVELS[key],
                'stats': {
                    'word_count': len(text.split()),
                    'sentence_count': len(sent_tokenize(text)),
                    'unique_words': len(set(self.tokenize(text, remove_stopwords=False)))
                },
                'word_frequencies': self.get_word_frequencies(text, top_n=100),
                'characters': self.extract_names(text, key),
                'distinctive_words': self.get_distinctive_words(novel_texts, key)
            }

        # Extract topics across all novels
        print("\nExtracting topics...")
        topics, distributions = self.extract_topics(novel_texts)
        results['topics'] = topics
        results['topic_distributions'] = distributions

        # Cross-novel comparison
        print("\nGenerating comparisons...")
        all_word_freqs = {}
        for key, data in results['novels'].items():
            all_word_freqs[key] = dict(data['word_frequencies'])

        # Find common important words across novels
        common_words = set()
        for freqs in all_word_freqs.values():
            common_words.update(list(freqs.keys())[:50])

        results['comparison']['common_words'] = {}
        for word in list(common_words)[:50]:
            results['comparison']['common_words'][word] = {
                key: all_word_freqs[key].get(word, 0)
                for key in NOVELS.keys()
            }

        return results

    def save_results(self, results, output_path='data/analysis.json'):
        """Save analysis results to JSON."""
        output_file = self.base_path / output_path
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        print(f"\nResults saved to {output_file}")


def main():
    """Main entry point."""
    setup_nltk()

    analyzer = AustenAnalyzer()
    results = analyzer.analyze_all()
    analyzer.save_results(results)

    # Print summary
    print("\n" + "="*50)
    print("ANALYSIS SUMMARY")
    print("="*50)

    for key, data in results['novels'].items():
        print(f"\n{data['metadata']['title']} ({data['metadata']['year']})")
        print(f"  Words: {data['stats']['word_count']:,}")
        print(f"  Sentences: {data['stats']['sentence_count']:,}")
        print(f"  Top characters: {', '.join([c[0] for c in data['characters'][:5]])}")

    print(f"\n\nDiscovered {len(results['topics'])} main topics:")
    for topic in results['topics']:
        print(f"  - {topic['label']}: {', '.join(topic['words'][:5])}")


if __name__ == '__main__':
    main()

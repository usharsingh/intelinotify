"""
Feature Extractor for converting text changes into structured feature vectors.
Extracts features for ML classification including similarity, keywords, length, and position.
"""
import nltk
from typing import List, Dict, Any
from dataclasses import dataclass
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import logging

from .comparator import Change, ChangeType

logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

from nltk.corpus import stopwords
from nltk.stem import PorterStemmer


@dataclass
class FeatureConfig:
    """Configuration for feature extraction."""
    keywords: List[str]
    similarity_method: str = "cosine"  # cosine, jaccard, levenshtein


@dataclass
class FeatureVector:
    """Structured feature vector for ML classification."""
    similarity_score: float  # 0.0 to 1.0
    keyword_matches: List[str]
    change_length: int
    position_ratio: float  # 0.0 (top) to 1.0 (bottom)
    change_type: str


class FeatureExtractor:
    """
    Converts text changes into structured feature vectors for ML classification.
    
    Extracts features including:
    - Similarity score between old and new text
    - Keyword matches
    - Change length
    - Position within document
    - Change type
    """
    
    def __init__(self, config: FeatureConfig):
        """
        Initialize Feature Extractor.
        
        Args:
            config: Feature extraction configuration
        """
        self.config = config
        self.stemmer = PorterStemmer()
        self.stop_words = set(stopwords.words('english'))
        self.tfidf_vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=1000
        )
    
    def extract_features(
        self,
        change: Change,
        total_changes: int = 1
    ) -> FeatureVector:
        """
        Extract features from a change.
        
        Args:
            change: Change object to extract features from
            total_changes: Total number of changes in the document (for position ratio)
        
        Returns:
            FeatureVector with extracted features
        """
        # Calculate similarity score
        similarity_score = self._calculate_similarity(change)
        
        # Find keyword matches
        keyword_matches = self._find_keyword_matches(change)
        
        # Calculate change length
        change_length = self._calculate_change_length(change)
        
        # Calculate position ratio
        position_ratio = change.position / max(total_changes, 1)
        
        return FeatureVector(
            similarity_score=similarity_score,
            keyword_matches=keyword_matches,
            change_length=change_length,
            position_ratio=position_ratio,
            change_type=change.change_type.value
        )
    
    def _calculate_similarity(self, change: Change) -> float:
        """
        Calculate similarity score between old and new sentences.
        
        Args:
            change: Change object
        
        Returns:
            Similarity score between 0.0 and 1.0
        """
        # For ADDED or REMOVED changes, similarity is 0
        if change.change_type in [ChangeType.ADDED, ChangeType.REMOVED]:
            return 0.0
        
        # For MODIFIED changes, calculate similarity
        if not change.old_sentence or not change.new_sentence:
            return 0.0
        
        if self.config.similarity_method == "cosine":
            return self._cosine_similarity(change.old_sentence, change.new_sentence)
        elif self.config.similarity_method == "jaccard":
            return self._jaccard_similarity(change.old_sentence, change.new_sentence)
        elif self.config.similarity_method == "levenshtein":
            return self._levenshtein_similarity(change.old_sentence, change.new_sentence)
        else:
            logger.warning(f"Unknown similarity method: {self.config.similarity_method}, using cosine")
            return self._cosine_similarity(change.old_sentence, change.new_sentence)
    
    def _cosine_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity using TF-IDF."""
        try:
            # Fit and transform both texts
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([text1, text2])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def _jaccard_similarity(self, text1: str, text2: str) -> float:
        """Calculate Jaccard similarity."""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 and not words2:
            return 1.0
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def _levenshtein_similarity(self, text1: str, text2: str) -> float:
        """Calculate normalized Levenshtein similarity."""
        # Simple Levenshtein distance implementation
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0
        
        # Create distance matrix
        m, n = len(text1), len(text2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        # Initialize base cases
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        
        # Fill matrix
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if text1[i-1] == text2[j-1]:
                    dp[i][j] = dp[i-1][j-1]
                else:
                    dp[i][j] = 1 + min(
                        dp[i-1][j],    # deletion
                        dp[i][j-1],    # insertion
                        dp[i-1][j-1]   # substitution
                    )
        
        # Normalize to 0-1 range (1 = identical, 0 = completely different)
        max_len = max(m, n)
        distance = dp[m][n]
        similarity = 1.0 - (distance / max_len)
        
        return similarity
    
    def _find_keyword_matches(self, change: Change) -> List[str]:
        """
        Find keyword matches in the change text.
        
        Uses stemming for better matching.
        
        Args:
            change: Change object
        
        Returns:
            List of matched keywords
        """
        if not self.config.keywords:
            return []
        
        # Get text to search
        text = ""
        if change.new_sentence:
            text = change.new_sentence
        elif change.old_sentence:
            text = change.old_sentence
        
        if not text:
            return []
        
        # Tokenize and stem text
        words = nltk.word_tokenize(text.lower())
        stemmed_words = {self.stemmer.stem(word) for word in words if word.isalnum()}
        
        # Check for keyword matches
        matches = []
        for keyword in self.config.keywords:
            stemmed_keyword = self.stemmer.stem(keyword.lower())
            if stemmed_keyword in stemmed_words:
                matches.append(keyword)
        
        return matches
    
    def _calculate_change_length(self, change: Change) -> int:
        """
        Calculate the length of the change in characters.
        
        Args:
            change: Change object
        
        Returns:
            Length in characters
        """
        if change.change_type == ChangeType.ADDED and change.new_sentence:
            return len(change.new_sentence)
        elif change.change_type == ChangeType.REMOVED and change.old_sentence:
            return len(change.old_sentence)
        elif change.change_type == ChangeType.MODIFIED:
            # Use the longer of the two
            old_len = len(change.old_sentence) if change.old_sentence else 0
            new_len = len(change.new_sentence) if change.new_sentence else 0
            return max(old_len, new_len)
        else:
            return 0
    
    def features_to_dict(self, features: FeatureVector) -> Dict[str, Any]:
        """
        Convert FeatureVector to dictionary for storage.
        
        Args:
            features: FeatureVector object
        
        Returns:
            Dictionary representation
        """
        return {
            "similarity_score": features.similarity_score,
            "keyword_matches": features.keyword_matches,
            "change_length": features.change_length,
            "position_ratio": features.position_ratio,
            "change_type": features.change_type
        }
    
    def features_to_array(self, features: FeatureVector) -> np.ndarray:
        """
        Convert FeatureVector to numpy array for ML model input.
        
        Args:
            features: FeatureVector object
        
        Returns:
            Numpy array of features
        """
        # Encode change type as one-hot
        change_type_encoding = {
            "ADDED": [1, 0, 0],
            "REMOVED": [0, 1, 0],
            "MODIFIED": [0, 0, 1]
        }
        
        change_type_vector = change_type_encoding.get(features.change_type, [0, 0, 0])
        
        # Combine all features
        feature_array = [
            features.similarity_score,
            len(features.keyword_matches),  # Number of keyword matches
            features.change_length,
            features.position_ratio,
        ] + change_type_vector
        
        return np.array(feature_array, dtype=np.float32)

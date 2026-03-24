"""
Comparator for detecting differences between snapshots at sentence level.
Uses NLP for sentence tokenization and sequence alignment for diff detection.
"""
import nltk
from typing import List, Optional
from dataclasses import dataclass
from enum import Enum
from difflib import SequenceMatcher
import logging

from ..models.snapshot import Snapshot

logger = logging.getLogger(__name__)

# Download required NLTK data (should be done during setup)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)


class ChangeType(str, Enum):
    """Type of change detected."""
    ADDED = "ADDED"
    REMOVED = "REMOVED"
    MODIFIED = "MODIFIED"


@dataclass
class Change:
    """Represents a detected change between snapshots."""
    change_type: ChangeType
    old_sentence: Optional[str]
    new_sentence: Optional[str]
    position: int


@dataclass
class ComparisonResult:
    """Result of comparing two snapshots."""
    url: str
    current_snapshot_id: int
    previous_snapshot_id: int
    changes: List[Change]
    has_changes: bool


class Comparator:
    """
    Detects differences between consecutive snapshots at sentence level.
    
    Uses NLTK for sentence tokenization and sequence alignment algorithm
    (similar to diff) to identify added, removed, and modified sentences.
    """
    
    def __init__(self, similarity_threshold: float = 0.8):
        """
        Initialize Comparator.
        
        Args:
            similarity_threshold: Threshold for considering sentences as modified
                                 vs completely different (0.0 to 1.0)
        """
        self.similarity_threshold = similarity_threshold
    
    def compare_snapshots(
        self,
        current: Snapshot,
        previous: Snapshot
    ) -> ComparisonResult:
        """
        Compare two snapshots and detect changes.
        
        Args:
            current: Current (newer) snapshot
            previous: Previous (older) snapshot
        
        Returns:
            ComparisonResult with detected changes
        """
        # Tokenize content into sentences
        current_sentences = self._tokenize_sentences(current.content)
        previous_sentences = self._tokenize_sentences(previous.content)
        
        # Detect changes using sequence alignment
        changes = self._detect_changes(previous_sentences, current_sentences)
        
        return ComparisonResult(
            url=current.website.url,
            current_snapshot_id=current.id,
            previous_snapshot_id=previous.id,
            changes=changes,
            has_changes=len(changes) > 0
        )
    
    def _tokenize_sentences(self, text: str) -> List[str]:
        """
        Tokenize text into sentences using NLTK.
        
        Args:
            text: Text to tokenize
        
        Returns:
            List of sentences
        """
        if not text or not text.strip():
            return []
        
        try:
            sentences = nltk.sent_tokenize(text)
            # Clean sentences
            sentences = [s.strip() for s in sentences if s.strip()]
            return sentences
        except Exception as e:
            logger.error(f"Error tokenizing sentences: {e}")
            # Fallback: split by periods
            sentences = [s.strip() + '.' for s in text.split('.') if s.strip()]
            return sentences
    
    def _detect_changes(
        self,
        old_sentences: List[str],
        new_sentences: List[str]
    ) -> List[Change]:
        """
        Detect changes between two lists of sentences using sequence alignment.
        
        Args:
            old_sentences: Sentences from previous snapshot
            new_sentences: Sentences from current snapshot
        
        Returns:
            List of detected changes
        """
        changes = []
        
        # Use SequenceMatcher to find matching blocks
        matcher = SequenceMatcher(None, old_sentences, new_sentences)
        opcodes = matcher.get_opcodes()
        
        position = 0
        
        for tag, i1, i2, j1, j2 in opcodes:
            if tag == 'equal':
                # Sentences are identical, no change
                position += (j2 - j1)
                continue
            
            elif tag == 'delete':
                # Sentences were removed
                for idx in range(i1, i2):
                    changes.append(Change(
                        change_type=ChangeType.REMOVED,
                        old_sentence=old_sentences[idx],
                        new_sentence=None,
                        position=position
                    ))
                    position += 1
            
            elif tag == 'insert':
                # Sentences were added
                for idx in range(j1, j2):
                    changes.append(Change(
                        change_type=ChangeType.ADDED,
                        old_sentence=None,
                        new_sentence=new_sentences[idx],
                        position=position
                    ))
                    position += 1
            
            elif tag == 'replace':
                # Sentences were modified or replaced
                # Check if they're similar (modified) or completely different (removed + added)
                old_block = old_sentences[i1:i2]
                new_block = new_sentences[j1:j2]
                
                # Try to match sentences within the blocks
                for old_idx, old_sent in enumerate(old_block):
                    best_match_idx = None
                    best_similarity = 0.0
                    
                    for new_idx, new_sent in enumerate(new_block):
                        similarity = self._calculate_similarity(old_sent, new_sent)
                        if similarity > best_similarity:
                            best_similarity = similarity
                            best_match_idx = new_idx
                    
                    if best_similarity >= self.similarity_threshold and best_match_idx is not None:
                        # Sentences are similar enough to be considered modified
                        changes.append(Change(
                            change_type=ChangeType.MODIFIED,
                            old_sentence=old_sent,
                            new_sentence=new_block[best_match_idx],
                            position=position
                        ))
                        # Mark as used
                        new_block[best_match_idx] = None
                    else:
                        # Sentence was removed
                        changes.append(Change(
                            change_type=ChangeType.REMOVED,
                            old_sentence=old_sent,
                            new_sentence=None,
                            position=position
                        ))
                    
                    position += 1
                
                # Add any remaining new sentences as additions
                for new_sent in new_block:
                    if new_sent is not None:
                        changes.append(Change(
                            change_type=ChangeType.ADDED,
                            old_sentence=None,
                            new_sentence=new_sent,
                            position=position
                        ))
                        position += 1
        
        return changes
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two text strings.
        
        Uses SequenceMatcher ratio for simplicity.
        
        Args:
            text1: First text
            text2: Second text
        
        Returns:
            Similarity score between 0.0 and 1.0
        """
        if not text1 or not text2:
            return 0.0
        
        return SequenceMatcher(None, text1, text2).ratio()

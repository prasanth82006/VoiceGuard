"""Local TF-IDF + cosine similarity detector for paraphrased/indirect violations."""

from typing import Any, Dict, List, Set, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.config import get_settings
from src.schemas import DetectionMethod, PolicyCategory, Severity, ViolationRecord


class MLDetector:
    """Detects paraphrased policy violations locally without external LLM APIs."""

    def __init__(self, threshold: float | None = None) -> None:
        settings = get_settings()
        self.threshold = threshold if threshold is not None else settings.ml_confidence_threshold
        self.human_low = settings.human_review_confidence_low
        self.human_high = settings.human_review_confidence_high

    def evaluate(
        self,
        transcript: List[Dict[str, Any]],
        policies: List[Dict[str, Any]],
        already_flagged: Set[Tuple[str, int]],
    ) -> List[ViolationRecord]:
        """Evaluate agent turns against policy ml_examples using TF-IDF cosine similarity.

        Note: The returned `confidence` is a TF-IDF cosine similarity score in [0, 1],
        not a calibrated probability.
        """
        violations: List[ViolationRecord] = []

        for policy in policies:
            examples = policy.get("detection_rules", {}).get("ml_examples", [])
            if not examples:
                continue

            for idx, turn in enumerate(transcript):
                if turn.get("speaker") != "agent":
                    continue
                if (policy["policy_id"], idx) in already_flagged:
                    continue

                text = turn.get("text", "").strip()
                if not text:
                    continue

                score = self._max_similarity(text, examples)
                if score >= self.threshold:
                    severity = Severity(policy["severity"])
                    uncertain = self.human_low <= score <= self.human_high
                    violations.append(
                        ViolationRecord(
                            policy_id=policy["policy_id"],
                            policy_name=policy["name"],
                            policy_version=policy["version"],
                            category=PolicyCategory(policy["category"]),
                            severity=severity,
                            detection_method=DetectionMethod.ML,
                            confidence=round(float(score), 4),
                            evidence_text=text,
                            speaker=turn["speaker"],
                            turn_index=idx,
                            explanation=(
                                f"Local TF-IDF similarity ({score:.2f}) exceeded threshold "
                                f"({self.threshold:.2f}) for paraphrased violation."
                            ),
                            requires_human_review=(uncertain or severity == Severity.CRITICAL),
                        )
                    )
        return violations

    @staticmethod
    def _max_similarity(text: str, examples: List[str]) -> float:
        corpus = [text] + examples
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        try:
            matrix = vectorizer.fit_transform(corpus)
        except ValueError:
            return 0.0
        sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return float(sims.max()) if len(sims) > 0 else 0.0

"""Mario's Dataset Engineering & Arabic Preprocessing package (Project 7, RAG).

Modules:
- config          : paths and ArabicRAGB configuration
- arabic_preprocessing : Alef/Ya normalization, tatweel/diacritics/whitespace cleaning
- data_loading    : ArabicRAGB loader with Hugging Face + offline fallback
- dataset_stats   : quality statistics for the dataset quality report
"""

__all__ = ["config", "arabic_preprocessing", "data_loading", "dataset_stats"]

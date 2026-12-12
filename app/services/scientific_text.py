"""Refuse unreadable PDF/control glyphs instead of guessing scientific symbols."""
import unicodedata


def ensure_readable(value):
    if isinstance(value,str):
        if any(unicodedata.category(c)=='Cc'and c not in'\n\r\t'for c in value):
            raise ValueError('Unreadable control characters in scientific text')
    elif isinstance(value,list):
        for item in value:ensure_readable(item)
    elif isinstance(value,dict):
        for item in value.values():ensure_readable(item)

import json
import re
import sys

def clean_definition(definition):
    # Remove parenthetical information like (transitive), [archaic], etc.
    # We want to keep the core meaning.
    
    # Remove (...)
    definition = re.sub(r'\([^)]*\)', '', definition)
    # Remove [...]
    definition = re.sub(r'\[[^]]*\]', '', definition)
    
    # Remove "to " from verbs if it's at the start
    definition = re.sub(r'^to ', '', definition.strip())
    
    # Split by ; or , and take the first part
    parts = re.split(r'[;,]', definition)
    if parts:
        definition = parts[0]
        
    return definition.strip()

def get_root_word(definition):
    # Check if the definition is just pointing to another word
    # e.g. "inflection of X", "plural of X", "alternative spelling of X"
    
    patterns = [
        # Catch-all for grammatical pointers
        # Matches things like:
        # "first-person singular present of haben"
        # "plural of Haus"
        # "inflection of gehen"
        # "past participle of machen"
        r'.*\bof\s+([A-Za-zäöüßÄÖÜẞ-]+)',
        
        # Fallbacks if "of" isn't used (rare in this dict but possible)
        r'inflection of\s+([A-Za-zäöüßÄÖÜẞ-]+)',
        r'plural of\s+([A-Za-zäöüßÄÖÜẞ-]+)',
        r'alternative spelling of\s+([A-Za-zäöüßÄÖÜẞ-]+)',
        r'alternative form of\s+([A-Za-zäöüßÄÖÜẞ-]+)',
    ]
    
    # We need to be careful not to match "King of Prussia" or "Member of Parliament".
    # So we should check if the words before "of" are grammatical terms.
    grammatical_terms = [
        "inflection", "plural", "singular", "genitive", "dative", "accusative", "nominative",
        "person", "present", "past", "future", "tense", "subjunctive", "imperative", "participle",
        "comparative", "superlative", "form", "spelling", "contraction", "clipping", "short",
        "dependent", "preterite", "definite", "indefinite", "article", "pronoun", "verb", "noun",
        "adjective", "adverb", "preposition", "conjunction", "interjection", "masculine", "feminine", "neuter"
    ]

    for pattern in patterns:
        match = re.search(pattern, definition)
        if match:
            # Check if it looks like a grammatical pointer
            pre_text = definition[:match.start(1)].lower()
            if " of " in definition:
                # Check if any grammatical term is in the pre-text
                if any(term in pre_text for term in grammatical_terms):
                    return match.group(1)
            else:
                # For patterns without "of" (if any), just accept
                return match.group(1)
            
    # Special case: "contraction of X"
    match = re.search(r'contraction of\s+([A-Za-zäöüßÄÖÜẞ-]+)', definition)
    if match:
        return match.group(1)
        
    return None

def convert_dictionary():
    raw_path = "raw_dictionary.json"
    output_path = "dictionary.json"
    
    print("Loading raw dictionary...")
    lookup = {}
    
    try:
        with open(raw_path, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    word = entry.get("", "")
                    definitions = entry.get("d", [])
                    pos = entry.get("p", [])
                    
                    if word:
                        lookup[word] = {"d": definitions, "p": pos}
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        print("Error: raw_dictionary.json not found.")
        return

    print(f"Loaded {len(lookup)} entries. Processing...")
    
    final_dict = {}
    
    # Helper to resolve a word
    memo = {}
    
    def resolve(word, depth=0):
        if depth > 10: # Increased depth
            return None
        if word in memo:
            return memo[word]
        
        if word not in lookup:
            return None
            
        entry = lookup[word]
        defs = entry["d"]
        
        # Strategy:
        # 1. Look for a definition that is NOT a reference to another word.
        # 2. If all are references, follow the first one.
        
        best_def = None
        root_ref = None
        
        for d in defs:
            root = get_root_word(d)
            if root:
                if not root_ref:
                    root_ref = root
            else:
                # This is a real definition
                cleaned = clean_definition(d)
                if cleaned:
                    # Heuristic: shorter is better for 1-to-1
                    if best_def is None or len(cleaned) < len(best_def):
                        best_def = cleaned
        
        if best_def:
            # If the definition is still very long, and we have a root ref, maybe the root ref has a better definition?
            # e.g. "made" -> "past participle of make" -> "create"
            # But if "made" has a def "created", that's fine.
            # Let's stick to best_def if found.
            memo[word] = best_def
            return best_def
        elif root_ref:
            # Recurse
            resolved = resolve(root_ref, depth + 1)
            if resolved:
                memo[word] = resolved
                return resolved
            else:
                return None
        
        return None

    count = 0
    for word in lookup:
        translation = resolve(word)
        if translation:
            final_dict[word] = translation
            count += 1
            
    # Manual overrides for extremely common words if they are still bad
    overrides = {
        "der": "the",
        "die": "the",
        "das": "the",
        "den": "the",
        "dem": "the",
        "des": "the",
        "ein": "a",
        "eine": "a",
        "einer": "a",
        "eines": "a",
        "einem": "a",
        "einen": "a",
        "Ich": "I",
        "ich": "I",
        "Du": "you",
        "du": "you",
        "Er": "he",
        "er": "he",
        "Sie": "she", 
        "sie": "she",
        "Es": "it",
        "es": "it",
        "Wir": "we",
        "wir": "we",
        "Ihr": "you",
        "ihr": "you",
        "ist": "is",
        "sind": "are",
        "war": "was",
        "wäre": "would be",
        "haben": "have",
        "hat": "has",
        "hatte": "had",
        "hab": "have",
        "werden": "become",
        "wird": "will",
        "würde": "would",
        "nicht": "not",
        "ja": "yes",
        "nein": "no",
        "und": "and",
        "oder": "or",
        "aber": "but",
        "dass": "that",
        "wenn": "if",
        "als": "as",
        "zu": "to",
        "nach": "to",
        "in": "in",
        "im": "in the",
        "ins": "in the",
        "von": "from",
        "für": "for",
        "mit": "with",
        "auf": "on",
        "an": "at",
        "bei": "by",
        "aus": "out",
        "um": "around",
        "wie": "how",
        "was": "what",
        "wer": "who",
        "wo": "where",
        "wann": "when",
        "warum": "why",
        "gut": "good",
        "schlecht": "bad",
        "groß": "big",
        "klein": "small",
        "neu": "new",
        "alt": "old",
        "Hallo": "hello",
        "hallo": "hello",
        "tschüss": "bye",
        "danke": "thanks",
        "bitte": "please",
        "mal": "just", # "let's do mal" -> "let's do just" (better than times)
        "klappt": "works",
        "muss": "must",
        "darf": "may",
        "kann": "can",
        "soll": "should",
        "will": "want",
        "möchte": "would like",
        "geht": "goes",
        "machen": "make",
        "tun": "do",
        "sagen": "say",
        "sehen": "see",
        "gehen": "go",
        "wissen": "know",
        "kommen": "come",
        "Morgen": "morning",
        "morgen": "tomorrow",
        "klar": "clear",
    }
    
    for k, v in overrides.items():
        final_dict[k] = v

    print(f"Processed {count} entries.")
    print(f"Saving to {output_path}...")
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(final_dict, f, ensure_ascii=False, indent=4)
    
    print("Done.")

if __name__ == "__main__":
    convert_dictionary()

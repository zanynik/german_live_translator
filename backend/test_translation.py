import json

def test_translation():
    print("Loading dictionary...")
    with open("dictionary.json", "r", encoding="utf-8") as f:
        dictionary = json.load(f)
    print(f"Dictionary loaded. Size: {len(dictionary)} entries.")
    
    test_sentences = [
        "Hallo Welt",
        "Das ist ein Test",
        "Ich gehe nach Hause",
        "Guten Morgen",
        "Wie geht es dir",
        "Die Autos sind schnell",
        "Er hat einen Hund",
        "Ich hab keine Lust mehr",
        "Ich würde jetzt gerne ins Bett gehen",
        "Alles klar"
    ]
    
    print("\nTesting translations:")
    for sentence in test_sentences:
        words = sentence.split()
        translated_words = []
        for word in words:
            # Remove punctuation for lookup (simple version)
            clean_word = word.strip(".,!?")
            
            translation = "?"
            # Try exact match
            if clean_word in dictionary:
                translation = dictionary[clean_word]
            # Try capitalized
            elif clean_word.capitalize() in dictionary:
                translation = dictionary[clean_word.capitalize()]
            # Try lowercase
            elif clean_word.lower() in dictionary:
                translation = dictionary[clean_word.lower()]
            
            translated_words.append(translation)
        
        print(f"Original: {sentence}")
        print(f"Translated: {' '.join(translated_words)}")
        print("-" * 20)

if __name__ == "__main__":
    test_translation()

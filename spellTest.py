from symspellpy.symspellpy import SymSpell, Verbosity

# Initialize SymSpell with max edit distance of 2
sym_spell = SymSpell(max_dictionary_edit_distance=2, prefix_length=7)

# Load frequency dictionary (term \t count)
sym_spell.load_dictionary("frequency_dictionary_en_82_765.txt", term_index=0, count_index=1)

# Sample misspelled words
sentences = [
    "WASHINGT",  # Should suggest "Washington"
    "ert",       # Could suggest "eat", "art", "yet", etc.
    "Sunda",     # Should suggest "Sunday"
    "eee",       # May not match anything meaningful
]

print("SymSpell Spell Correction:\n")
for sentence in sentences:
    suggestions = sym_spell.lookup(sentence, Verbosity.CLOSEST, max_edit_distance=2)
    if suggestions:
        corrected = suggestions[0].term
        print(f"Original:  {sentence}")
        print(f"Corrected: {corrected}\n")
    else:
        print(f"Original:  {sentence}")
        print("Corrected: [No suggestion found]\n")

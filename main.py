import random
import threading
import time
import tkinter as tk
from tkinter import messagebox
from mingus.containers import Note
import pygame.midi

# ==============================
# KONVERSI NADA KE NOMOR MIDI
# ==============================
NOTE_BASE = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8,
    "A": 9, "A#": 10, "Bb": 10, "B": 11
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def note_to_midi(note_name: str) -> int:
    """Konversi nama nada (misal 'C-4') menjadi nomor MIDI."""
    note_name = note_name.strip().replace("–", "-")
    parts = note_name.split("-")
    if len(parts) != 2:
        raise ValueError(f"Format nada tidak dikenali: {note_name}")
    base, octave = parts[0], int(parts[1])
    if base not in NOTE_BASE:
        raise ValueError(f"Nada tidak valid: {base}")
    return 12 * (octave + 1) + NOTE_BASE[base]

# ==============================
# DETEKSI JENIS CHORD
# ==============================
def detect_chord_type(chord_notes):
    """
    Mendeteksi jenis chord dari daftar nama nada.
    Mengembalikan tuple: (root, chord_type, chord_name)
    """
    if not chord_notes or len(chord_notes) < 2:
        return None, None, None
    
    # Normalisasi nama nada (ubah Db -> C#, Eb -> D#, dll)
    normalized = []
    for note in chord_notes:
        note = note.strip().upper()
        if note in NOTE_BASE:
            normalized.append(note)
    
    if not normalized:
        return None, None, None
    
    # Cari semua kemungkinan root
    for potential_root in normalized:
        root_semitone = NOTE_BASE[potential_root]
        
        # Hitung interval dari potential root
        intervals = []
        for note in normalized:
            note_semitone = NOTE_BASE[note]
            # Hitung interval, pastikan positif
            interval = (note_semitone - root_semitone) % 12
            intervals.append(interval)
        
        intervals.sort()
        
        # Cek tipe chord berdasarkan interval
        if intervals == [0, 4, 7]:
            return potential_root, "major", f"{potential_root} Major"
        elif intervals == [0, 3, 7]:
            return potential_root, "minor", f"{potential_root} Minor"
        elif intervals == [0, 4, 8]:
            return potential_root, "augmented", f"{potential_root} Augmented"
        elif intervals == [0, 3, 6]:
            return potential_root, "diminished", f"{potential_root} Diminished"
        elif intervals == [0, 4, 7, 10]:
            return potential_root, "dominant7", f"{potential_root}7"
        elif intervals == [0, 4, 7, 11]:
            return potential_root, "major7", f"{potential_root}maj7"
        elif intervals == [0, 3, 7, 10]:
            return potential_root, "minor7", f"{potential_root}m7"
        elif intervals == [0, 3, 6, 9]:
            return potential_root, "diminished7", f"{potential_root}dim7"
    
    return None, None, None

# ==============================
# PENGATURAN SUARA
# ==============================
pygame.midi.init()
player = pygame.midi.Output(0)
player.set_instrument(0)  # Piano akustik

# ==============================
# FUNGSI PEMAINAN NADA
# ==============================
def play_note(note_name, dur=0.5):
    midi_num = note_to_midi(note_name)
    player.note_on(midi_num, 120)
    time.sleep(dur)
    player.note_off(midi_num, 120)

def play_chord(notes, dur=1.0):
    midi_notes = [note_to_midi(n) for n in notes]
    for n in midi_notes:
        player.note_on(n, 120)
    time.sleep(dur)
    for n in midi_notes:
        player.note_off(n, 120)

# ==============================
# DATA NADA
# ==============================
ALL_NOTES = [f"{n}-{o}" for o in range(3, 6)
             for n in ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]]
NATURAL_NOTES = [f"{n}-{o}" for o in range(3, 6)
                 for n in ["C", "D", "E", "F", "G", "A", "B"]]

# ==============================
# FUNGSI PEMILIH NADA/CHORD
# ==============================
def get_random_note(prev_note=None, difficulty=1, no_sharp=False):
    notes = NATURAL_NOTES if no_sharp else ALL_NOTES
    idx = random.randint(0, len(notes) - 1)
    if prev_note and prev_note in notes:
        prev_idx = notes.index(prev_note)
        max_jump = max(2, difficulty * 3)
        idx = min(max(0, prev_idx + random.randint(-max_jump, max_jump)), len(notes) - 1)
    return notes[idx]

def get_random_chord(difficulty=1, no_sharp=False):
    notes = NATURAL_NOTES if no_sharp else ALL_NOTES
    base = random.choice(notes)
    
    if difficulty < 3:
        intervals = [4, 7]  # triad
    else:
        intervals = [4, 7, 10]  # 7th chord
    
    # Pisahkan note name dari octave
    base_note, base_octave = base.split("-")
    base_octave = int(base_octave)
    
    chord_notes_full = [base]  # Format lengkap untuk play_chord
    chord_notes_names = [base_note]  # Nama saja untuk display
    
    # Hitung semitone dari base note
    current_semitone = NOTE_BASE[base_note]
    
    for interval in intervals:
        # Tambah interval ke semitone
        new_semitone = current_semitone + interval
        octave_shift = new_semitone // 12
        note_in_octave = new_semitone % 12
        
        # Cari nama note dari semitone
        for note_name, semitone in NOTE_BASE.items():
            if semitone == note_in_octave:
                new_note_octave = base_octave + octave_shift
                new_note_full = f"{note_name}-{new_note_octave}"
                chord_notes_full.append(new_note_full)
                chord_notes_names.append(note_name)
                break
    
    # Filter chord yang mengandung nada '#' jika mode no_sharp aktif
    if no_sharp:
        filtered_full = []
        filtered_names = []
        for full, name in zip(chord_notes_full, chord_notes_names):
            if "#" not in name:
                filtered_full.append(full)
                filtered_names.append(name)
        if not filtered_full:
            return [base], [base_note]
        return filtered_full, filtered_names
    
    return chord_notes_full, chord_notes_names

def extract_note_name(full_note):
    """Ekstrak nama nada dari format lengkap (misal 'C-4' -> 'C')"""
    return full_note.split("-")[0]

# ==============================
# GUI TKINTER
# ==============================
class PianoTrainerGUI:
    def __init__(self, master):
        self.master = master
        master.title("🎹 Piano Trainer")
        master.geometry("550x580")

        self.mode = tk.StringVar(value="note")
        self.guess_mode = tk.StringVar(value="notes")  # notes atau chord_type
        self.difficulty = tk.IntVar(value=1)
        self.no_sharp = tk.BooleanVar(value=False)
        self.prev_note = None
        self.current_note = None
        self.current_chord = None
        self.current_chord_type = None
        self.score = 0
        self.total = 0

        # Frame utama dengan grid untuk centering
        main_frame = tk.Frame(master)
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Content frame
        content_frame = tk.Frame(main_frame)
        content_frame.grid(row=0, column=0, sticky="")

        tk.Label(content_frame, text="Piano Trainer", font=("Arial", 16, "bold")).pack(pady=10)

        # Mode
        mode_frame = tk.Frame(content_frame)
        tk.Label(mode_frame, text="Mode:").pack(side=tk.LEFT)
        tk.Radiobutton(mode_frame, text="Tebak Nada", variable=self.mode, value="note", command=self.update_guess_mode_visibility).pack(side=tk.LEFT)
        tk.Radiobutton(mode_frame, text="Tebak Chord", variable=self.mode, value="chord", command=self.update_guess_mode_visibility).pack(side=tk.LEFT)
        mode_frame.pack(pady=5)

        # Guess Mode (hanya untuk chord)
        self.guess_frame = tk.Frame(content_frame)
        tk.Label(self.guess_frame, text="Mode Tebakan:").pack(side=tk.LEFT)
        tk.Radiobutton(self.guess_frame, text="Nama Nada", variable=self.guess_mode, value="notes").pack(side=tk.LEFT)
        tk.Radiobutton(self.guess_frame, text="Jenis Chord", variable=self.guess_mode, value="chord_type").pack(side=tk.LEFT)
        self.guess_frame.pack(pady=5)

        # Difficulty
        diff_frame = tk.Frame(content_frame)
        tk.Label(diff_frame, text="Tingkat Kesulitan (1-5):").pack(side=tk.LEFT)
        tk.Spinbox(diff_frame, from_=1, to=5, textvariable=self.difficulty, width=5).pack(side=tk.LEFT)
        diff_frame.pack(pady=5)

        # Checkbox no sharp
        tk.Checkbutton(content_frame, text="Mode tanpa nada # (hanya natural)", variable=self.no_sharp).pack(pady=5)

        # Tombol
        tk.Button(content_frame, text="Putar Nada/Chord dari Rendah ke Tinggi", command=self.play_all_notes, width=40).pack(pady=5)
        tk.Button(content_frame, text="Mainkan Nada/Chord", command=self.play_random, width=40).pack(pady=5)

        # Input untuk tebakan
        input_frame = tk.Frame(content_frame)
        tk.Label(input_frame, text="Tebakan:", font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        self.guess_input = tk.Entry(input_frame, width=20, font=("Arial", 10))
        self.guess_input.pack(side=tk.LEFT, padx=5)
        self.guess_input.bind("<Return>", lambda e: self.check_guess())
        tk.Button(input_frame, text="Cek", command=self.check_guess, width=5).pack(side=tk.LEFT, padx=2)
        tk.Button(input_frame, text="Ulang", command=self.replay_current, width=5).pack(side=tk.LEFT, padx=2)
        input_frame.pack(pady=10)

        # Status
        self.status = tk.Label(content_frame, text="Siap. Klik 'Mainkan Nada/Chord' untuk memulai.", fg="gray", wraplength=480)
        self.status.pack(pady=5)

        # Score
        self.score_label = tk.Label(content_frame, text="Skor: 0/0", font=("Arial", 11, "bold"))
        self.score_label.pack(pady=5)

        # Result frame
        self.result_frame = tk.Frame(content_frame)
        self.result_label = tk.Label(self.result_frame, text="", font=("Arial", 12, "bold"))
        self.result_label.pack()
        self.result_frame.pack(pady=5)

        # Exit button
        tk.Button(content_frame, text="Keluar", command=self.close, width=20).pack(pady=5)

        # Set visibility awal
        self.update_guess_mode_visibility()

    def update_guess_mode_visibility(self):
        """Tampilkan/sembunyikan Mode Tebakan berdasarkan mode yang dipilih"""
        if self.mode.get() == "chord":
            self.guess_frame.pack(pady=5)
        else:
            self.guess_frame.pack_forget()

    def play_all_notes(self):
        def _run():
            mode = self.mode.get()
            no_sharp = self.no_sharp.get()
            
            if mode == "note":
                self.status.config(text="Memainkan seluruh nada...")
                notes = NATURAL_NOTES if no_sharp else ALL_NOTES
                for note in notes:
                    note_name = note.split("-")[0]
                    self.status.config(text=f"Memainkan: {note_name}")
                    self.master.update()
                    play_note(note, 0.5)
                self.status.config(text="Selesai memainkan nada.")
            else:
                # Mode chord
                self.status.config(text="Memainkan chord dari rendah ke tinggi...")
                notes = NATURAL_NOTES if no_sharp else ALL_NOTES
                
                # Ambil root notes unik (tanpa octave)
                root_notes = []
                for note in notes:
                    root = note.split("-")[0]
                    if root not in root_notes:
                        root_notes.append(root)
                
                # Untuk setiap root, buat chord major dan mainkan
                for root in root_notes:
                    # Cari first occurrence dari root note
                    base_full = None
                    for note in notes:
                        if note.split("-")[0] == root:
                            base_full = note
                            break
                    
                    if not base_full:
                        continue
                    
                    base_note, base_octave = base_full.split("-")
                    base_octave = int(base_octave)
                    current_semitone = NOTE_BASE[base_note]
                    
                    # Buat major chord (intervals: 0, 4, 7)
                    chord_notes_full = [base_full]
                    chord_notes_names = [base_note]
                    
                    for interval in [4, 7]:
                        new_semitone = current_semitone + interval
                        octave_shift = new_semitone // 12
                        note_in_octave = new_semitone % 12
                        
                        for note_name, semitone in NOTE_BASE.items():
                            if semitone == note_in_octave:
                                new_note_octave = base_octave + octave_shift
                                new_note_full = f"{note_name}-{new_note_octave}"
                                chord_notes_full.append(new_note_full)
                                chord_notes_names.append(note_name)
                                break
                    
                    # Filter sharp jika perlu
                    if no_sharp:
                        filtered_full = []
                        filtered_names = []
                        for full, name in zip(chord_notes_full, chord_notes_names):
                            if "#" not in name:
                                filtered_full.append(full)
                                filtered_names.append(name)
                        if filtered_full:
                            chord_notes_full = filtered_full
                            chord_notes_names = filtered_names
                    
                    # Deteksi jenis chord
                    chord_root, chord_type, chord_name = detect_chord_type(chord_notes_names)
                    
                    # Update status dengan nama chord yang sedang diputar
                    self.status.config(text=f"Memainkan: {chord_name}")
                    self.master.update()
                    
                    # Putar chord
                    play_chord(chord_notes_full, 1.2)
                
                self.status.config(text="Selesai memainkan chord.")
        threading.Thread(target=_run, daemon=True).start()

    def play_random(self):
        def _run():
            self.guess_input.delete(0, tk.END)
            self.result_label.config(text="")
            difficulty = self.difficulty.get()
            no_sharp = self.no_sharp.get()
            if self.mode.get() == "note":
                self.current_note = get_random_note(self.prev_note, difficulty, no_sharp)
                self.current_chord = None
                self.prev_note = self.current_note
                self.status.config(text="Mendengarkan nada...")
                self.master.update()
                play_note(self.current_note)
                self.status.config(text="Ketik tebakan Anda (contoh: C, D#, Bb):")
            else:
                self.current_chord = get_random_chord(difficulty, no_sharp)
                self.current_note = None
                
                # Deteksi jenis chord
                root, chord_type, chord_name = detect_chord_type(self.current_chord[1])
                self.current_chord_type = chord_name
                
                self.status.config(text=f"Mendengarkan chord...")
                self.master.update()
                play_chord(self.current_chord[0])
                
                guess_type = self.guess_mode.get()
                if guess_type == "chord_type":
                    self.status.config(text="Tebak jenis chordnya (contoh: C Major, Am7, G7):")
                else:
                    self.status.config(text="Tebak nama-nama nada yang ada (contoh: C, E, G):")

        threading.Thread(target=_run, daemon=True).start()

    def replay_current(self):
        def _run():
            self.guess_input.delete(0, tk.END)
            self.result_label.config(text="")
            if self.current_note:
                self.status.config(text="Memutar ulang nada...")
                play_note(self.current_note)
                self.status.config(text="Nada diputar. Ketik tebakan Anda (contoh: C, D#, Bb):")
            elif self.current_chord:
                self.status.config(text="Memutar ulang chord...")
                play_chord(self.current_chord[0])
                guess_type = self.guess_mode.get()
                if guess_type == "chord_type":
                    self.status.config(text=f"Chord diputar. Tebak jenis chordnya:")
                else:
                    self.status.config(text="Chord diputar. Tebak nama-nama nada yang ada:")
        threading.Thread(target=_run, daemon=True).start()

    def check_guess(self):
        if self.mode.get() == "note" and self.current_note:
            self.check_note_guess()
        elif self.mode.get() == "chord" and self.current_chord:
            if self.guess_mode.get() == "chord_type":
                self.check_chord_type_guess()
            else:
                self.check_chord_notes_guess()

    def check_note_guess(self):
        guess = self.guess_input.get().strip().upper()
        if not guess:
            self.result_label.config(text="Masukkan tebakan!", fg="orange")
            return

        correct_note = extract_note_name(self.current_note)
        self.total += 1

        if guess == correct_note:
            self.score += 1
            self.result_label.config(text="✓ Benar!", fg="green")
        else:
            self.result_label.config(text=f"✗ Salah! Jawabannya: {correct_note}", fg="red")

        self.score_label.config(text=f"Skor: {self.score}/{self.total}")
        self.guess_input.delete(0, tk.END)

    def check_chord_notes_guess(self):
        guess = self.guess_input.get().strip().upper()
        if not guess:
            self.result_label.config(text="Masukkan tebakan!", fg="orange")
            return

        correct_notes = self.current_chord[1]  # Ambil nama nada saja (index 1)
        guess_notes = [n.strip() for n in guess.split(",")]

        self.total += 1

        # Normalisasi dan bandingkan
        guess_normalized = set(guess_notes)
        correct_normalized = set(correct_notes)

        if guess_normalized == correct_normalized:
            self.score += 1
            self.result_label.config(text="✓ Benar!", fg="green")
        else:
            self.result_label.config(text=f"✗ Salah! Jawabannya: {', '.join(correct_notes)}", fg="red")

        self.score_label.config(text=f"Skor: {self.score}/{self.total}")
        self.guess_input.delete(0, tk.END)

    def check_chord_type_guess(self):
        guess = self.guess_input.get().strip()
        if not guess:
            self.result_label.config(text="Masukkan tebakan!", fg="orange")
            return

        correct_chord_type = self.current_chord_type
        self.total += 1

        # Normalisasi untuk perbandingan (case-insensitive)
        if guess.upper() == correct_chord_type.upper():
            self.score += 1
            self.result_label.config(text="✓ Benar!", fg="green")
        else:
            self.result_label.config(text=f"✗ Salah! Jawabannya: {correct_chord_type}", fg="red")

        self.score_label.config(text=f"Skor: {self.score}/{self.total}")
        self.guess_input.delete(0, tk.END)

    def close(self):
        player.close()
        pygame.midi.quit()
        self.master.destroy()

# ==============================
# MAIN
# ==============================
if __name__ == "__main__":
    root = tk.Tk()
    app = PianoTrainerGUI(root)
    root.mainloop()
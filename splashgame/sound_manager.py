"""
Sound manager for the Splash Game.
Handles loading and playing of all sound effects and background music.
"""

import pygame
import os
import random
import time
from typing import Dict, Optional


class SoundManager:
    """Manages all game sounds and music."""
    
    def __init__(self) -> None:
        """Initialize the sound manager."""
        # Initialize pygame mixer
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Sound effects dictionary
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        
        # Background music
        self.current_bgm: Optional[pygame.mixer.Sound] = None
        self.bgm_volume = 0.3  # 30% volume for background music
        self.sfx_volume = 0.7   # 70% volume for sound effects
        
        # Hit sound cooldown to prevent multiple sounds
        self.last_hit_time = 0
        self.hit_cooldown = 0.1  # 100ms cooldown between hit sounds
        
        # Load all sounds
        self._load_sounds()
    
    def _load_sounds(self) -> None:
        """Load all sound files from the sounds directory."""
        sounds_dir = "sounds"
        
        if not os.path.exists(sounds_dir):
            print(f"Warning: Sounds directory '{sounds_dir}' not found")
            return
        
        # Sound effect mappings
        sound_files = {
            # Hit sounds for different dart colors
            "hit_1": "hit_1.MP3",
            "hit_2": "hit_2.MP3", 
            "hit_3": "hit_3.MP3",
            "hit_4": "hit_4.MP3",
            
            # Special effects
            "button_hit": "button_hit.mp3",
            "explosive_hit": "explosive_hit.mp3",
            "random_hit": "random_hit.mp3",
            "special_item": "special_item.mp3",
            
            # Background music
            "bgm_title": "bgm-title.mp3",
            "bgm_play": "bgm-play.mp3",
            "bgm_summary": "bgm-summary.mp3"
        }
        
        # Load each sound file
        for sound_name, filename in sound_files.items():
            filepath = os.path.join(sounds_dir, filename)
            if os.path.exists(filepath):
                try:
                    self.sounds[sound_name] = pygame.mixer.Sound(filepath)
                    print(f"Loaded sound: {sound_name}")
                except pygame.error as e:
                    print(f"Error loading sound {filename}: {e}")
            else:
                print(f"Warning: Sound file not found: {filepath}")
    
    def play_sound(self, sound_name: str, volume: Optional[float] = None) -> None:
        """Play a sound effect."""
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            if volume is not None:
                sound.set_volume(volume)
            else:
                sound.set_volume(self.sfx_volume)
            sound.play()
        else:
            print(f"Warning: Sound '{sound_name}' not found")
    
    def play_hit_sound(self, color_index: int) -> None:
        """Play a random hit sound from the available hit sounds with cooldown."""
        current_time = time.time()
        
        # Check if enough time has passed since last hit sound
        if current_time - self.last_hit_time >= self.hit_cooldown:
            hit_sounds = ["hit_1", "hit_2", "hit_3", "hit_4"]
            # Randomly pick one of the hit sounds
            random_hit = random.choice(hit_sounds)
            self.play_sound(random_hit)
            self.last_hit_time = current_time
    
    def play_special_bullet_hit(self) -> None:
        """Play sound for special bullet hit."""
        self.play_sound("special_item")
    
    def play_explosive_hit(self) -> None:
        """Play sound for explosive bullet hit."""
        self.play_sound("explosive_hit")
    
    def play_button_sound(self) -> None:
        """Play button press sound."""
        self.play_sound("button_hit")
    
    def play_background_music(self, music_name: str) -> None:
        """Play background music."""
        if music_name in self.sounds:
            # Stop current background music
            if self.current_bgm:
                self.current_bgm.stop()
            
            # Start new background music
            self.current_bgm = self.sounds[music_name]
            self.current_bgm.set_volume(self.bgm_volume)
            self.current_bgm.play(loops=-1)  # Loop indefinitely
        else:
            print(f"Warning: Background music '{music_name}' not found")
    
    def stop_background_music(self) -> None:
        """Stop current background music."""
        if self.current_bgm:
            self.current_bgm.stop()
            self.current_bgm = None
    
    def set_sfx_volume(self, volume: float) -> None:
        """Set sound effects volume (0.0 to 1.0)."""
        self.sfx_volume = max(0.0, min(1.0, volume))
    
    def set_bgm_volume(self, volume: float) -> None:
        """Set background music volume (0.0 to 1.0)."""
        self.bgm_volume = max(0.0, min(1.0, volume))
        if self.current_bgm:
            self.current_bgm.set_volume(self.bgm_volume)
    
    def cleanup(self) -> None:
        """Clean up sound resources."""
        self.stop_background_music()
        pygame.mixer.quit()

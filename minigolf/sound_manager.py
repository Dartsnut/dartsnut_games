"""Sound manager for handling all audio operations."""

import pygame
import config


class SoundManager:
    """Manages all audio operations including BGM and sound effects."""
    
    def __init__(self, asset_manager):
        """Initialize the sound manager.
        
        Args:
            asset_manager: AssetManager instance for loading sounds
        """
        self.asset_manager = asset_manager
        self.audio_available = True
        self.sound_last_play_times = {}
        
        # Initialize audio
        self._init_audio()
        
        # Load sounds
        self.bgm_path = asset_manager.load_music("bgm.mp3")
        self.hit_sound = asset_manager.load_sound("hit.mp3")
        self.land_sound = asset_manager.load_sound("land.mp3")
        self.miss_sound = asset_manager.load_sound("miss.mp3")
        self.win_sound = asset_manager.load_sound("win.mp3")
        self.putting_sound = asset_manager.load_sound("putting.mp3")
        self.keydown_sound = asset_manager.load_sound("keydown.mp3")
        self.hooray_sound = asset_manager.load_sound("hooray.mp3")
        self.birdy_sound = asset_manager.load_sound("birdy.mp3")
        self.eagle_sound = asset_manager.load_sound("eagle.mp3")
    
    def _init_audio(self):
        """Initialize pygame audio system."""
        pygame.mixer.pre_init(
            config.AUDIO_FREQUENCY,
            config.AUDIO_SIZE,
            config.AUDIO_CHANNELS,
            config.AUDIO_BUFFER
        )
        try:
            pygame.mixer.init()
        except pygame.error as exc:
            self.audio_available = False
            print(f"Audio disabled: {exc}")
    
    def play_bgm(self, restart=False):
        """Play background music.
        
        Args:
            restart: If True, restart music even if already playing
        """
        if not self.audio_available or not self.bgm_path:
            return
        if restart or not pygame.mixer.music.get_busy():
            try:
                pygame.mixer.music.load(self.bgm_path)
                pygame.mixer.music.play(-1)
            except pygame.error as exc:
                print(f"Failed to play BGM: {exc}")
    
    def stop_bgm(self):
        """Stop background music."""
        if self.audio_available:
            pygame.mixer.music.stop()
    
    def play_sound_effect(self, sound, cooldown_ms=config.SOUND_COOLDOWN_MS):
        """Play a sound effect with cooldown to prevent spam.
        
        Args:
            sound: pygame.mixer.Sound object to play
            cooldown_ms: Minimum milliseconds between plays of same sound
        """
        if self.audio_available and sound:
            now = pygame.time.get_ticks()
            last_play = self.sound_last_play_times.get(id(sound))
            if last_play is not None and now - last_play < cooldown_ms:
                return
            sound.play()
            self.sound_last_play_times[id(sound)] = now

    def play_keydown_sound(self):
        """Play the keydown sound effect if available."""
        self.play_sound_effect(self.keydown_sound)

    def play_putting_sound(self):
        """Play the putting state hit sound effect if available."""
        self.play_sound_effect(self.putting_sound)

    def play_win_score_sound(self, score_delta):
        """Play a win-state stinger based on the player's score delta."""
        if score_delta == 0:
            sound = self.hooray_sound
        elif score_delta == -1:
            sound = self.birdy_sound
        elif score_delta < -1:
            sound = self.eagle_sound
        else:
            sound = self.win_sound
        self.play_sound_effect(sound)
    
    def clear_cooldowns(self):
        """Clear all sound cooldown timers."""
        self.sound_last_play_times.clear()

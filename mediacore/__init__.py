"""小狗影音库 mediacore。"""
from .core import MediaLibrary, MediaItem, parse_filename, build_play_command, VERSION
__all__=["MediaLibrary","MediaItem","parse_filename","build_play_command","VERSION"]
__version__=VERSION

"""Publisher names and launcher settings shared by the regional source tools."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Distribution:
    launcher: str
    territory: str
    games: tuple
    locale: str
    runner: str
    page_host: str = ''

    @property
    def process_locale(self):
        return self.locale.replace('-', '_') + '.UTF-8'


PROFILES = {
    'inn-games-eu': Distribution('Inn.games', 'Europe', ('Lineage 2',), 'en-US',
                                 'Innova/4game_global/Inn.games.exe', 'launcher.eu.4game.com'),
    '4game-ru': Distribution('4game', 'Russia, Ukraine, Georgia and CIS',
                             ('Lineage 2', 'Lineage 2 Legacy'), 'ru-RU',
                             '4Game/4game_cis/4Game CIS.exe', 'launcher.ru.4game.com'),
    'purple-na': Distribution('PURPLE', 'North American service', ('Lineage II',), 'en-US',
                              'NC/Purple/PurpleLauncher.exe'),
}


def distribution(config):
    return PROFILES[config.get('distribution', 'inn-games-eu')]

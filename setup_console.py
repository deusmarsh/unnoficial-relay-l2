"""Choose a distribution and follow the existing source setup in Terminal."""
import argparse
import curses
from dataclasses import dataclass, field
import json
import os
import signal
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time

from regional_profiles import PROFILES

ROOT = Path(__file__).resolve().parent
EVENT = '@@LINEAGE_SETUP@@'

# Results from docs/experiments/2026-11-29-regional-clients.
# Game start means the game process loaded, not that it reached a server.
ACCOUNTS = {
    'inn-games-eu': 'Inn.games account (Innova Europe)',
    '4game-ru': '4game account for the CIS service',
    'purple-na': 'PLAYNC account from an eligible registration country',
}
RESULTS = {
    'inn-games-eu': [('Lineage 2', False, 'World entry, recurring reconnects')],
    '4game-ru': [('Lineage 2 Legacy', True, 'Played for about 30 minutes'),
                 ('Lineage 2', False, 'World entry, recurring reconnects')],
    'purple-na': [('Lineage II', False, 'Test Wine build: exits before server selection')],
}


def menu():
    print('Lineage II  /  Choose a launcher')
    print('Observed on Apple Silicon   ✓ confirmed   – unconfirmed\n')
    for i, (key, region) in enumerate(PROFILES.items(), 1):
        print(f'{i}. {region.launcher}  ·  {region.territory}')
        print('   ' + ACCOUNTS[key])
        for game, playable, detail in RESULTS[key]:
            mark = '✓' if playable else '–'
            print(f'   {game}   ✓ Launcher opens   ✓ Game starts   {mark} Playable')
            print('   ' + detail)
        print()


def choose():
    while True:
        choice = input('Launcher number (Enter to cancel): ').strip()
        if not choice:
            raise SystemExit(0)
        if choice in tuple(map(str, range(1, len(PROFILES) + 1))):
            return list(PROFILES)[int(choice) - 1]
        print('Choose a number from the list.')


@dataclass
class Stage:
    name: str
    status: str = 'In progress'
    details: list = field(default_factory=list)
    expanded: bool = True


class Console:
    def __init__(self, screen, title, log):
        self.screen, self.title, self.log = screen, title, log
        self.stages = []
        self.focus = 0
        if screen:
            screen.keypad(True)
            screen.timeout(150)

    def stage(self, title, detail=''):
        if self.stages:
            self.stages[-1].status = 'Done'
            self.stages[-1].expanded = False
        self.stages.append(Stage(title, details=[detail] if detail else []))
        self.focus = len(self.stages) - 1
        if not self.screen:
            print(title, detail, flush=True)

    def draw(self, prompt=''):
        screen = self.screen
        if not screen:
            time.sleep(0.15)
            return None
        height, width = screen.getmaxyx()
        screen.erase()
        rows = []
        focus_row = 0
        for i, stage in enumerate(self.stages):
            if i == self.focus:
                focus_row = len(rows)
            marker = '▾' if stage.expanded else '▸'
            rows.append((f'{marker} {stage.name}  ·  {stage.status}',
                         curses.A_BOLD if i == self.focus else curses.A_NORMAL))
            if stage.expanded:
                for line in stage.details:
                    rows.extend(('    ' + s, curses.A_DIM)
                                for s in textwrap.wrap(line, max(8, width - 6)))
        footer = textwrap.wrap(prompt or '↑↓ select   Space expand/collapse', max(8, width - 2))
        available = max(0, height - len(footer) - 2)
        top = min(focus_row, max(0, len(rows) - available))
        screen.addnstr(0, 0, self.title, max(1, width - 1), curses.A_BOLD)
        for y, (s, style) in enumerate(rows[top:top + available], 1):
            screen.addnstr(y, 0, s, max(1, width - 1), style)
        for y, line in enumerate(footer[:height-1], max(0, height-len(footer))):
            screen.addnstr(y, 0, line, max(1, width - 1))
        screen.refresh()
        key = screen.getch()
        if key in (curses.KEY_DOWN, curses.KEY_UP):
            self.focus = max(0, min(len(self.stages)-1, self.focus + (1 if key == curses.KEY_DOWN else -1)))
        elif key == ord(' '):
            stage = self.stages[self.focus]
            stage.expanded = not stage.expanded
        return key

    def respond(self, event):
        confirm = event['response'] == 'confirm'
        message = event['message'] + (' [y/N]' if confirm else ' [Enter to continue]')
        if not self.screen:
            return input(message + ' ')
        while True:
            key = self.draw(message)
            if key in (10, 13, curses.KEY_ENTER):
                return ''
            if confirm and key in map(ord, 'yYnN'):
                return chr(key).lower()

    def run(self, name, command, detail):
        self.stage(name, detail)
        # Use a regular file: Wine's background processes can retain stderr
        # after the official installer exits. A pipe would wait for them too.
        with tempfile.TemporaryFile() as out:
            offset = 0
            pending = b''
            failure = ''
            first_stage = True
            with subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE, stdout=out,
                                  stderr=subprocess.STDOUT, start_new_session=True) as child:
                try:
                    while True:
                        code = child.poll()
                        data = os.pread(out.fileno(), 65536, offset)
                        offset += len(data)
                        if data:
                            self.log.write(data)
                            self.log.flush()
                        pending += data
                        lines = pending.split(b'\n')
                        pending = lines.pop()
                        for raw in lines:
                            line = raw.decode(errors='replace').strip()
                            if line.startswith(EVENT):
                                event = json.loads(line[len(EVENT):])
                                if event['kind'] == 'stage':
                                    if first_stage:
                                        self.stages.pop()
                                        first_stage = False
                                    self.stage(event['title'], event.get('detail', ''))
                                elif event['kind'] == 'failed':
                                    failure = event['message']
                                elif event['kind'] == 'prompt':
                                    answer = self.respond(event)
                                    child.stdin.write((answer + '\n').encode())
                                    child.stdin.flush()
                            elif line.startswith('Verified: '):
                                self.stages[-1].details.append(line)
                        if code is not None and not data:
                            if pending:
                                self.log.write(pending)
                            if code:
                                raise RuntimeError(failure or f'{self.stages[-1].name} stopped (exit {code}).')
                            break
                        self.draw()
                except BaseException:
                    if child.poll() is None:
                        os.killpg(child.pid, signal.SIGTERM)
                    raise
        self.stages[-1].status = 'Done'


def setup(console, profile, args):
    region = PROFILES[profile]
    script = [sys.executable, '-u']
    work = args.work_dir.resolve()
    if profile == 'inn-games-eu':
        if args.runtime or args.installer:
            raise ValueError('Inn.games uses its own source setup. Use --work-dir to resume it.')
        console.run('Innova setup', [*script, ROOT / 'install.py', '--gui', '--work-dir', work],
                    'Preparing the European launcher')
        console.run('Open Inn.games', [ROOT / 'dev', 'run'], 'Opening the official launcher')
        return
    data = args.data.resolve()
    saved = data / profile / 'config.local.json'
    command = [*script, ROOT / 'regional.py']
    if not saved.exists() and not args.runtime:
        console.run('Prepare Wine', [*script, ROOT / 'install.py', '--gui', '--prepare-only', '--regional-runtime',
                                    '--work-dir', work], 'Checking the pinned runtime')
    runtime = args.runtime or work / 'config.prepared.json'
    options = ['--installer', args.installer] if args.installer else []
    console.run('Install ' + region.launcher,
                [*command, 'setup', profile, '--runtime', runtime, '--data', data, '--progress', *options],
                'Complete the publisher prompts in the official installer window.')
    console.run('Open ' + region.launcher, [*command, 'run', profile, '--data', data],
                'Sign in and select your game in the official launcher.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--profile', choices=PROFILES)
    parser.add_argument('--runtime', type=Path, help='Use an existing prepared regional runtime')
    parser.add_argument('--data', type=Path, default=ROOT / '.regional')
    parser.add_argument('--work-dir', type=Path, default=ROOT / '.local-metal-audio-v2')
    parser.add_argument('--installer', type=Path, help='Use a cached regional publisher installer')
    args = parser.parse_args()
    menu()
    if args.list:
        return
    profile = args.profile or choose()
    from bootstrap_setup import ensure_prerequisites
    ensure_prerequisites()
    os.umask(0o077)
    logs = args.data.resolve() / 'logs'
    logs.mkdir(exist_ok=True, parents=True, mode=0o700)
    with tempfile.NamedTemporaryFile(prefix='setup-', suffix='.log', dir=logs, delete=False) as log:
        def start(screen=None):
            setup(Console(screen, 'Lineage II  /  ' + PROFILES[profile].launcher, log), profile, args)
        try:
            if sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get('TERM', 'dumb') != 'dumb':
                curses.wrapper(start)
            else:
                start()
        finally:
            print('Setup log: ' + log.name)
        print('Continue in ' + PROFILES[profile].launcher + '.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, EOFError) as exc:
        sys.exit('Setup stopped: ' + str(exc))

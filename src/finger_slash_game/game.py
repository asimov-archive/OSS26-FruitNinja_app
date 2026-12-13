"""Pygame 창을 열고 메뉴·플레이·게임 오버 화면을 오가는 메인 게임 루프.

구성:
    WIDTH, HEIGHT, FPS, BUTTON: 창 크기, 목표 프레임률, 시작·재시작 버튼 영역.
    _read_mouse_state(): MouseInput에 넘길 마우스 상태를 읽는다.
    _draw_menu(): 시작·게임 오버 화면의 점수와 버튼을 그린다.
    _draw_input_menu(), _click_input_menu(): 시작 화면 손/마우스·웹캠 버튼을 그리고 클릭을 처리한다.
    _draw_pause(), _pause_action(): 웹캠이 끊겼을 때 일시정지 화면을 그리고 누른 버튼을 찾는다.
    run(): 입력 → 궤적 → GameSession → ScreenFlow → render 순서로 매 프레임을 돈다.

input_manager·fingertip_trail·hover_button·screen_flow·play_session·render·high_score를
불러와 연결하며, main.py와 테스트(test_game_loop 등)가 run을 호출한다.
"""

import pygame

from finger_slash_game.fingertip_trail import FingertipTrail
from finger_slash_game.high_score import load_high_score, save_high_score
from finger_slash_game.hover_button import HoverButton
from finger_slash_game.input_menu import InputMenu
from finger_slash_game.screen_flow import Screen, ScreenFlow
from finger_slash_game.slicing import FRAME_MARGIN

from finger_slash_game.camera_pause import CameraPause
from finger_slash_game.input_manager import CameraLostError, HandInput, MouseInput, MouseState, PositionInput
from finger_slash_game.play_session import GameSession
from finger_slash_game.render import draw_background, draw_hud, draw_objects, draw_trail

WIDTH, HEIGHT = 1280, 720
FPS = 60
MAX_HOVER_SAMPLE_GAP = 0.25  # 60 FPS에서 일시적 지연은 허용하되 긴 공백은 체류에 넣지 않는다.
BUTTON = (WIDTH // 2 - 110, HEIGHT // 2, 220, 58)
MODE_BUTTONS = {"hand": (WIDTH // 2 - 110, HEIGHT // 2 + 80, 105, 44),
                "mouse": (WIDTH // 2 + 5, HEIGHT // 2 + 80, 105, 44)}  # 시작 화면 입력 방식 버튼
MODE_LABELS = {"hand": "손", "mouse": "마우스"}
CAMERA_BUTTONS = {-1: (WIDTH // 2 - 110, HEIGHT // 2 + 136, 44, 44), 1: (WIDTH // 2 + 66, HEIGHT // 2 + 136, 44, 44)}
PAUSE_BUTTONS = {"reconnect": (WIDTH // 2 - 110, HEIGHT // 2 + 80, 220, 44),  # 웹캠이 끊겼을 때 일시정지 버튼
                 "mouse": (WIDTH // 2 - 110, HEIGHT // 2 + 192, 220, 44),  # 사이(+136)에 ◀ N번 ▶
                 "quit": (WIDTH // 2 - 110, HEIGHT // 2 + 248, 220, 44)}
PAUSE_LABELS = {"reconnect": "재연결", "mouse": "마우스로 계속", "quit": "종료"}
KOREAN_FONTS = "malgungothic,applesdgothicneo,applegothic,nanumgothic,notosanscjkkr"  # 없으면 기본 글꼴


def _read_mouse_state() -> MouseState:
    """왼쪽 버튼 상태와 현재 마우스 픽셀 좌표를 반환한다.

    Returns:
        (왼쪽 버튼을 눌렀는지, (x, y)) 튜플.
    """
    return pygame.mouse.get_pressed()[0], pygame.mouse.get_pos()


def _draw_menu(surface, font, flow, progress):
    """시작 또는 재시작 버튼과 최고 점수(게임 오버면 이번 점수도)를 그린다.

    Args:
        surface: 그릴 대상 Surface.
        font: 글자를 그릴 폰트.
        flow: 현재 화면과 점수를 가진 ScreenFlow.
        progress: 버튼 체류 진행률(0~1). 버튼을 이만큼 채운다.
    """
    label = "START" if flow.screen is Screen.START else "RESTART"
    caption = f"Best: {flow.high_score}"
    if flow.screen is Screen.GAME_OVER:
        caption = f"Score: {flow.game.score}   {caption}"
    header = font.render(caption, True, "white")
    surface.blit(header, header.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 32)))
    pygame.draw.rect(surface, "#244155", BUTTON, border_radius=8)
    pygame.draw.rect(surface, "#2dd4bf", (*BUTTON[:2], int(BUTTON[2] * progress), BUTTON[3]))
    text = font.render(label, True, "white")
    surface.blit(text, text.get_rect(center=pygame.Rect(BUTTON).center))


def _draw_buttons(surface, font, buttons, texts):
    """(영역, 글자, 강조 여부) 버튼들과 화면 가운데 (글자, 색, 세로 위치) 글자들을 그린다."""
    for rect, label, selected in buttons:
        pygame.draw.rect(surface, "#2dd4bf" if selected else "#244155", rect, border_radius=8)
        text = font.render(label, True, "white")
        surface.blit(text, text.get_rect(center=pygame.Rect(rect).center))
    for label, color, y in texts:
        text = font.render(label, True, color)
        surface.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y)))


def _draw_input_menu(surface, font, menu):
    """손/마우스 버튼(고른 쪽 강조)과 ◀ N번 ▶ 웹캠 버튼을 그린다. 웹캠을 열지 못했으면 안내도 그린다."""
    buttons = [(rect, MODE_LABELS[mode], menu.mode == mode) for mode, rect in MODE_BUTTONS.items()]
    buttons += [(rect, "◀" if step < 0 else "▶", False) for step, rect in CAMERA_BUTTONS.items()]
    _draw_buttons(surface, font, buttons, [(f"{menu.camera}번", "white", 158), (menu.error or "", "#f87171", 214)])


def _draw_pause(surface, font, pause):
    """멈춘 게임 위를 어둡게 덮고 웹캠이 끊긴 안내, 일시정지 버튼, ◀ N번 ▶ 웹캠 버튼을 그린다."""
    surface.fill((96, 96, 96), special_flags=pygame.BLEND_MULT)
    buttons = [(rect, PAUSE_LABELS[name], False) for name, rect in PAUSE_BUTTONS.items()]
    buttons += [(rect, "◀" if step < 0 else "▶", False) for step, rect in CAMERA_BUTTONS.items()]
    _draw_buttons(surface, font, buttons, [(pause.message or "", "#f87171", 40), (f"{pause.camera}번", "white", 158)])


def _pause_action(pos):
    """일시정지 화면에서 마우스로 누른 버튼 이름(◀▶는 -1·1)을 돌려준다. 버튼 밖이면 None."""
    buttons = {**PAUSE_BUTTONS, **CAMERA_BUTTONS}
    return next((name for name, rect in buttons.items() if pygame.Rect(rect).collidepoint(pos)), None)


def _click_input_menu(menu, pos):
    """마우스로 누른 위치에 있는 입력 방식 버튼을 고르거나 웹캠 번호를 바꾼다."""
    for mode, rect in MODE_BUTTONS.items():
        if pygame.Rect(rect).collidepoint(pos):
            menu.select(mode)
    for step, rect in CAMERA_BUTTONS.items():
        if pygame.Rect(rect).collidepoint(pos):
            menu.cycle(step)


def run(
    max_frames: int | None = None, *, mouse_input: bool = False, score_path: str | None = None,
    seed: int | None = None, position_input: PositionInput | None = None, fixed_dt: float | None = None,
    menu: InputMenu | None = None, pause: CameraPause | None = None,
) -> int:
    """게임 루프를 실행하고 그린 프레임 수를 돌려준다.

    PLAYING 화면에서는 매 프레임 입력 → 궤적 → GameSession.update → 화면 전환 → 그리기
    순서로 진행한다. 베기 판정에는 원래 좌표만 쓰고, 부드럽게 한 궤적은 그리기에만 쓴다.
    메뉴 버튼은 입력 방식과 상관없이 마우스 왼쪽 클릭으로도 누를 수 있다.

    Args:
        max_frames: 이만큼 프레임을 그린 뒤 멈춘다. None이면 창을 닫을 때까지 돈다.
        mouse_input: True면 왼쪽 버튼을 누른 위치를 입력으로 쓴다. 입력 위치는 항상 원으로 표시한다.
        score_path: 최고 점수 JSON 파일 경로. None이면 사용자 데이터 폴더(high_score.default_score_path).
        seed: 새 GameSession의 발사 순서를 재현할 난수 시드.
        position_input: 테스트 등에서 주입할 입력. None이 아니면 거짓으로 평가되는 객체라도
            그대로 쓰고, mouse_input보다 우선한다.
        fixed_dt: 주면 실제 시간 대신 매 프레임 이 값(초)을 dt로 쓰고 기다리지 않는다 (테스트용).
        menu: 주면 시작 화면에 손/마우스 버튼을 보이고 고른 입력을 쓴다. 게임을 시작할 때
            menu.save()로 고른 값을 저장한다. position_input·mouse_input보다 우선한다.
        pause: 주면 손 입력이 끊겼을 때(CameraLostError) 끝내지 않고 게임을 멈춘 채 일시정지
            화면을 보여 준다. 재연결·◀▶ 웹캠 변경·마우스로 계속·종료를 클릭으로 고른다. 메뉴가 있고
            시작·게임 오버 화면에서 끊기면 일시정지 대신 마우스로 바꾸고 안내한다(menu.lose).
    Returns:
        그린 프레임 수.
    Raises:
        pygame.error: 창을 만들 수 없을 때(예: 디스플레이가 없는 환경).
        CameraLostError: pause 없이 손 입력이 끊겼을 때.
    Examples:
        >>> run(max_frames=1, fixed_dt=1 / FPS)  # doctest: +SKIP
        1
    """
    pygame.init()
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("FingerSlash")
        clock = pygame.time.Clock()
        font = pygame.font.Font(None, 36)
        korean_font = pygame.font.SysFont(KOREAN_FONTS, 26)
        flow = ScreenFlow(lambda: GameSession(WIDTH, HEIGHT, seed), load_high_score, save_high_score, score_path)
        button = HoverButton(BUTTON, max_gap=MAX_HOVER_SAMPLE_GAP)
        trail = FingertipTrail()
        frames = 0
        running = True
        mouse = MouseInput(_read_mouse_state)
        source = position_input if position_input is not None else (mouse if mouse_input else None)
        while running and (max_frames is None or frames < max_frames):
            clicks = []
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    clicks.append(event.pos)
            if menu is not None and flow.screen is Screen.START:  # 시작한 뒤에는 고른 입력을 그대로 쓴다
                for pos in clicks:
                    _click_input_menu(menu, pos)
                source = menu.hand if menu.mode == "hand" else mouse
            for action in map(_pause_action, clicks) if pause is not None and pause.active else ():
                if action == "quit":
                    running = False
                elif action in CAMERA_BUTTONS:
                    pause.cycle(action)
                elif action == "mouse":
                    pause.use_mouse()
                    source = mouse
                elif action == "reconnect" and (hand := pause.reconnect()) is not None:
                    source = hand
                trail.update(None)  # 끊기기 전 위치와 이어진 베기가 생기지 않게 지운다
            paused = pause is not None and pause.active
            dt = clock.tick(FPS) / 1000 if fixed_dt is None else fixed_dt
            now = pygame.time.get_ticks() / 1000 if fixed_dt is None else frames * fixed_dt
            try:
                position = source.get_position() if source is not None and not paused else None
            except CameraLostError:
                if menu is not None and flow.screen is not Screen.PLAYING:  # 메뉴 화면이면 마우스로 바꾸고 안내
                    menu.lose(source)
                    source = mouse
                elif pause is None:
                    raise
                else:
                    pause.lose(source)
                    paused = True
                position = None
            trail.update(position)  # None이면 궤적과 이전 위치를 함께 지운다
            raw = trail.raw_positions()
            previous = flow.screen
            if previous is Screen.PLAYING and not paused:  # 일시정지 중에는 과일·폭탄·시간이 멈춘다
                flow.game.update(dt, raw[-2] if len(raw) >= 2 else None, position)
            clicked = any(pygame.Rect(BUTTON).collidepoint(pos) for pos in clicks)
            activated = previous is not Screen.PLAYING and not paused and (button.update(position, now) or clicked)
            flow.update(activated)
            if menu is not None and previous is Screen.START and flow.screen is Screen.PLAYING:
                menu.save()
                if pause is not None:  # 끊기면 시작할 때 고른 번호로 재연결한다(일시정지 중 바꾼 번호는 저장 안 함)
                    pause.camera = menu.camera
            if flow.screen is not previous:
                button = HoverButton(BUTTON, max_gap=MAX_HOVER_SAMPLE_GAP)
                trail.update(None)
            # 손 입력(HandInput)이면 손끝 좌표와 같은 가운데 영역의 웹캠 프레임을, 아니면 바탕색만 그린다
            margin = FRAME_MARGIN if isinstance(source, HandInput) else 0.0
            draw_background(screen, getattr(source, "frame", None), margin)
            if flow.screen is Screen.PLAYING:
                draw_objects(screen, flow.game.active)
                draw_trail(screen, trail)
                draw_hud(screen, font, flow.game, flow.high_score)
            else:
                _draw_menu(screen, font, flow, button.progress)
                if menu is not None and flow.screen is Screen.START:
                    _draw_input_menu(screen, korean_font, menu)
                elif menu is not None and menu.error:  # 게임 오버 화면에서 끊겼을 때 안내
                    _draw_buttons(screen, korean_font, [], [(menu.error, "#f87171", 214)])
            if paused:
                _draw_pause(screen, korean_font, pause)
            if position is not None:
                pygame.draw.circle(screen, (45, 212, 191), position, 6)
            pygame.display.flip()
            frames += 1
        return frames
    finally:
        pygame.quit()

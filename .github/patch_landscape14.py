#!/usr/bin/env python3
"""
Metrolist 14.x (KMP) classic 플레이어 가로모드 커스텀 패치

사용법:
    python patch_landscape14.py <Metrolist 소스 폴더>

수정 파일:
    shared/src/commonMain/kotlin/com/metrolist/shared/ui/player/PlayerLayout.kt

적용 내용 (플레이어 타입이 classic이고 TV가 아닌 가로모드에서만 동작):
 1. 좌측: 가사 모드를 켜든 끄든 항상 가사 표시 (영상 모드일 때만 영상)
 2. 우측 상단: 슬라이더 폭에 맞춘 정사각형 큰 앨범커버
    (모서리 곡률 = 재생 중 일시정지 버튼과 동일)
 3. 제목: 우측 영역 전체 폭, 길면 계속 반복해서 흐름
 4. 공유 / ... 버튼: 제목 아랫줄(아티스트 줄) 오른쪽으로 이동
 5. 작은 썸네일과 상단 'Now playing' 헤더 제거
"""
import re
import sys
from pathlib import Path

REL = "shared/src/commonMain/kotlin/com/metrolist/shared/ui/player/PlayerLayout.kt"
MARK = "// [custom-landscape-14]"

FUNC_START = "internal fun LandscapePlayerContent("
FUNC_END = "@Composable\nprivate fun PlayerActionButtons("


CUSTOM_HEADER = """if (customLayout) {
                            MARK_PLACEHOLDER
                            val customArtSize = minOf(rightPaneWidth, contentHeight * 0.5f)
                            val customArtShape = RoundedCornerShape(primaryControlSize / 3)
                            if (!showVideoSurface &&
                                !usesFullscreenThumbnail &&
                                !usesCanvasThumbnail &&
                                currentSong?.displayThumbnail != null
                            ) {
                                Box(
                                    modifier = Modifier.fillMaxWidth(),
                                    contentAlignment = Alignment.Center,
                                ) {
                                    Box(
                                        contentAlignment = Alignment.Center,
                                        modifier =
                                            Modifier
                                                .requiredSize(customArtSize)
                                                .artworkSwipe(
                                                    enabled = artworkSwipeEnabled,
                                                    sensitivity = artworkSwipeSensitivity,
                                                    onPrevious = viewModel::previous,
                                                    onNext = viewModel::next,
                                                ).artworkSeekGestures(
                                                    seekEnabled = !isListenTogetherGuest,
                                                    stepMs = artworkSeekStepMs,
                                                    onTap = null,
                                                    tapLabel = null,
                                                    progressive = Settings.shared.seekExtraSeconds,
                                                    onSeek = onArtworkSeek,
                                                ),
                                    ) {
                                        CrossfadeArtwork(
                                            animate = LocalPlayerContentActive.current,
                                            currentUrl = requireNotNull(currentSong?.displayThumbnail),
                                            nextUrl = crossfadeNextArtworkUrl,
                                            progress = artworkCrossfadeProgress,
                                            contentDescription = stringResource(Res.string.album_art),
                                            modifier =
                                                Modifier
                                                    .requiredSize(customArtSize)
                                                    .clip(customArtShape),
                                            contentScale = ContentScale.Crop,
                                        )
                                        artworkOverlay(
                                            Modifier.requiredSize(customArtSize).clip(customArtShape),
                                        )
                                        SeekFeedbackOverlay(
                                            feedback = seekFeedback,
                                            visible = seekFeedbackVisible,
                                        )
                                    }
                                }
                                Spacer(modifier = Modifier.height(if (compactHeight) 8.dp else 16.dp))
                            }

                            Column(modifier = Modifier.fillMaxWidth()) {
                                Text(
                                    text = currentSong?.title ?: stringResource(Res.string.unknown),
                                    style =
                                        if (compactHeight) {
                                            MaterialTheme.typography.titleLarge
                                        } else {
                                            MaterialTheme.typography.headlineSmall
                                        },
                                    color = controlsColor,
                                    maxLines = 1,
                                    softWrap = false,
                                    overflow = TextOverflow.Ellipsis,
                                    modifier =
                                        Modifier
                                            .fillMaxWidth()
                                            .clipToBounds()
                                            .clickable(enabled = currentSong?.albumId != null) {
                                                currentSong?.albumId?.let(onNavigateToAlbum)
                                            }.playbackMarquee(
                                                iterations = if (LocalPlayerContentActive.current) Int.MAX_VALUE else 0,
                                                initialDelayMillis = 1000,
                                                velocity = 30.dp,
                                            ),
                                )
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    PlayerArtistLine(
                                        artists = currentSong?.artists,
                                        onNavigateToArtist = onNavigateToArtist,
                                        iterations = if (LocalPlayerContentActive.current) 1 else 0,
                                        style =
                                            if (compactHeight) {
                                                MaterialTheme.typography.bodyMedium
                                            } else {
                                                MaterialTheme.typography.bodyLarge.copy(
                                                    fontSize = 18.sp,
                                                )
                                            },
                                        color = controlsColor.copy(alpha = 0.9f),
                                        modifier =
                                            Modifier
                                                .weight(1f)
                                                .clip(RoundedCornerShape(10.dp))
                                                .padding(vertical = 4.dp),
                                    )
                                    Spacer(modifier = Modifier.width(12.dp))
                                    VintageClassicActionButtons(
                                        isLyricsVisible = uiState.isLyricsVisible,
                                        isLyricsExpanded = false,
                                        shareDescription = stringResource(Res.string.share),
                                        expandDescription = stringResource(Res.string.expand),
                                        collapseDescription = stringResource(Res.string.collapse),
                                        moreDescription = stringResource(Res.string.more_options),
                                        moreLyricsDescription = stringResource(Res.string.more_lyrics_options),
                                        onToggleLyricsExpanded = {},
                                        onShowLyricsMenu = {
                                            hapticManager.perform(HapticEvent.PRESS)
                                            onShowLyricsMenu()
                                        },
                                        onShareClick = {
                                            hapticManager.perform(HapticEvent.PRESS)
                                            onShareSong()
                                        },
                                        onShowPlayerMenu = {
                                            hapticManager.perform(HapticEvent.PRESS)
                                            onShowPlayerMenu()
                                        },
                                        buttonColor = controlsColor,
                                        onButtonColor = vintageOnButtonColor(controlsColor),
                                        showExpandButton = false,
                                    )
                                }
                            }
                        } else """.replace("MARK_PLACEHOLDER", MARK)


def replace_once(text, old, new, name, regex=False):
    if regex:
        found = list(re.finditer(old, text))
        if len(found) != 1:
            sys.exit(f"[실패] '{name}' 위치를 찾지 못했어요 (발견 {len(found)}개). 소스 버전이 14.0.1이 맞는지 확인해 주세요.")
        m = found[0]
        return text[: m.start()] + new(m) + text[m.end():]
    if text.count(old) != 1:
        sys.exit(f"[실패] '{name}' 위치를 찾지 못했어요 (발견 {text.count(old)}개). 소스 버전이 14.0.1이 맞는지 확인해 주세요.")
    return text.replace(old, new, 1)


def main():
    if len(sys.argv) < 2:
        sys.exit("사용법: python patch_landscape14.py <Metrolist 소스 폴더>")
    path = Path(sys.argv[1]) / REL
    if not path.is_file():
        sys.exit(f"파일을 찾지 못했어요: {path}")

    src = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if MARK in src:
        sys.exit("이미 패치된 파일이에요. (중복 적용 방지)")

    a = src.find(FUNC_START)
    b = src.find(FUNC_END, a)
    if a < 0 or b < 0:
        sys.exit("[실패] LandscapePlayerContent 함수를 찾지 못했어요.")
    head, body, tail = src[:a], src[a:b], src[b:]

    # 1) 상단 'Now playing' 헤더 자리 제거 (TV는 그대로)
    body = replace_once(
        body,
        "if (showTopVideoSwitch || playerType == PlayerType.CLASSIC) {",
        "if (showTopVideoSwitch || (playerType == PlayerType.CLASSIC && isTv)) {",
        "controlsTopPadding",
    )
    body = replace_once(
        body,
        "val isVintage = playerType == PlayerType.VINTAGE\n",
        "val isVintage = playerType == PlayerType.VINTAGE\n        val customLayout = isClassic && !isTv\n",
        "customLayout 선언",
    )
    body = replace_once(
        body,
        "if (!showTopVideoSwitch && isClassic) {",
        "if (!showTopVideoSwitch && isClassic && isTv) {",
        "classic 상단 헤더",
    )

    # 2) 좌측: 항상 가사 (영상 모드일 때만 영상)
    body = replace_once(
        body,
        "targetState = uiState.isLyricsVisible,\n"
        "                            transitionSpec = { fadeIn() togetherWith fadeOut() },\n"
        "                            label = \"landscapeLyricsToggle\",",
        "targetState = uiState.isLyricsVisible || (customLayout && !showVideoSurface),\n"
        "                            transitionSpec = { fadeIn() togetherWith fadeOut() },\n"
        "                            label = \"landscapeLyricsToggle\",",
        "좌측 가사 전환",
    )

    # 3) 우측 컨트롤 영역은 위에서부터 배치
    body = replace_once(
        body,
        "} else if (centerControls) {\n                                Arrangement.Center",
        "} else if (centerControls && !customLayout) {\n                                Arrangement.Center",
        "컨트롤 배치",
    )

    # 4) 우측 상단 큰 커버 + 제목/버튼 헤더
    header_pat = (
        r"Column\(modifier = Modifier\.fillMaxWidth\(\)\) \{\s*"
        r"Row\(\s*modifier = Modifier\.fillMaxWidth\(\),\s*"
        r"horizontalArrangement = Arrangement\.SpaceBetween,\s*"
        r"verticalAlignment = Alignment\.CenterVertically,\s*\) \{\s*"
        r"AnimatedVisibility\(\s*"
        r"visible = uiState\.isLyricsVisible && currentSong\?\.displayThumbnail != null,"
    )
    body = replace_once(
        body, header_pat, lambda m: CUSTOM_HEADER + m.group(0), "제목/버튼 헤더", regex=True
    )

    path.write_text(head + body + tail, encoding="utf-8", newline="\n")
    print(f"패치 완료: {path}")


if __name__ == "__main__":
    main()

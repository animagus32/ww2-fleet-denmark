import {displayText} from './i18n/translate.mjs';
import {chapters, endMinute, formatClock, shipPose, ships} from './denmark-strait-data.mjs';
import {createScene} from './denmark-strait-scene.mjs';
import {createReplaySound} from './denmark-strait-audio.mjs';
import {replayCues, screenSecondsPerMinute} from './denmark-strait-cues.mjs';

const get = id => document.getElementById(id);
const viewport = get('viewport');
const sea = get('sea');
const chart = get('chart');
const labels = document.querySelector('.ship-labels');
const progress = get('progress');
const play = get('play');
const status = get('view-status');
const sceneView = get('scene-view');
const chartView = get('chart-view');
const cameraButtons = [...document.querySelectorAll('[data-camera]')];
const shipButtons = [...document.querySelectorAll('[data-ship]')];
const names = {overview: '舰队全景', wales: '威尔士亲王甲板', eugen: '欧根亲王甲板', guns: '威尔士亲王主炮'};
const colors = {british: '#9ac6cf', german: '#d9a68b'};

let minute = 0;
let playing = false;
let mode = 'scene';
let camera = 'overview';
let selected = null;
let activeChapter;
let scene;
let request = 0;
let lastFrame = 0;
let speed = 1;
let includeStartingCue = true;
let audible = true;
const soundButton = get('battle-sound');
const sound = createReplaySound(get('battle-sea'), () => {
    setAudible(false);
    soundButton.title = '声音未能启动，点击重试';
});
function syncSound() {
    sound.setActive(playing && audible && !document.hidden);
}
function setAudible(value) {
    audible = value;
    soundButton.setAttribute('aria-pressed', String(value));
    soundButton.textContent = value ? '声音 开' : '声音 关';
    soundButton.title = value ? '静音' : '开启战斗音效';
    syncSound();
}
soundButton.addEventListener('click', () => setAudible(!audible));
get('speed').onclick = () => {
    speed = speed === 4 ? 1 : speed * 2;
    get('speed').textContent = speed + '×';
    get('speed').setAttribute('aria-label','切换回放速度，当前 ' + speed + ' 倍');
};

const chapterButtons = chapters.map(chapter => {
    const button = document.createElement('button');
    button.type = 'button';
    const clock = document.createElement('span');
    clock.textContent = formatClock(chapter.minute);
    const title = document.createElement('small');
    title.textContent = chapter.title;
    button.append(clock, title);
    button.addEventListener('click', () => seek(chapter.minute));
    get('chapters').append(button);
    return button;
});

function setPlaying(value) {
    playing = value;
    lastFrame = 0;
    syncSound();
    const label = playing ? '暂停' : minute >= endMinute ? '重新播放' : '播放';
    play.classList.toggle('is-playing', playing);
    play.setAttribute('aria-label', label);
    play.title = label;
    invalidate();
}

function seek(value) {
    minute = value;
    includeStartingCue = true;
    setPlaying(false);
}

function updateInterface() {
    const time = formatClock(minute);
    if (get('clock').value !== time) {
        get('clock').value = time;
        progress.setAttribute('aria-valuetext', time);
    }
    progress.value = minute;
    const index = chapters.findLastIndex(chapter => chapter.minute <= minute);
    if (index !== activeChapter) {
        activeChapter = index;
        const chapter = chapters[index];
        get('event-time').textContent = formatClock(chapter.minute);
        get('event-title').textContent = chapter.title;
        get('event-text').textContent = chapter.text;
        chapterButtons.forEach((button, i) => {
            if (i === index) button.setAttribute('aria-current', 'step');
            else button.removeAttribute('aria-current');
        });
    }
}

function shotName() {
    if (mode === 'chart') return '示意航迹';
    if (selected === 'hood' && minute >= 10.85) return '胡德沉没处';
    return selected ? ships[selected].name : names[camera];
}

function drawChart() {
    const {width, height} = chart.getBoundingClientRect();
    const scale = Math.min(2, window.devicePixelRatio);
    if (chart.width !== Math.round(width * scale) || chart.height !== Math.round(height * scale)) {
        chart.width = Math.round(width * scale);
        chart.height = Math.round(height * scale);
    }
    const ctx = chart.getContext('2d');
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.fillStyle = '#172728';
    ctx.fillRect(0, 0, width, height);
    const step = 36;
    const plot = Math.min((width - 56) / 1540, (height - 106) / 1250);
    const x = value => width * .5 + (value + 230) * plot;
    const y = value => height * .48 + (value + 85) * plot;
    ctx.strokeStyle = '#344b49';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = width % step / 2; i < width; i += step) {
        ctx.moveTo(i, 0);
        ctx.lineTo(i, height);
    }
    for (let i = height % step / 2; i < height; i += step) {
        ctx.moveTo(0, i);
        ctx.lineTo(width, i);
    }
    ctx.stroke();
    ctx.fillStyle = '#ded6bd';
    ctx.font = '12px ui-monospace, monospace';
    ctx.textAlign = 'center';
    ctx.fillText('N', width - 28, 78);
    ctx.beginPath();
    ctx.moveTo(width - 28, 85);
    ctx.lineTo(width - 32, 95);
    ctx.lineTo(width - 24, 95);
    ctx.fill();

    for (const [id, ship] of Object.entries(ships)) {
        ctx.globalAlpha = selected && selected !== id ? .52 : 1;
        ctx.strokeStyle = colors[ship.side];
        ctx.setLineDash([4, 4]);
        ctx.beginPath();
        ship.route.forEach(([, px, pz], i) => {
            if (i === 0) ctx.moveTo(x(px), y(pz));
            else ctx.lineTo(x(px), y(pz));
        });
        ctx.stroke();
        ctx.setLineDash([]);
        const pose = shipPose(ship, minute);
        const sunk = id === 'hood' && minute >= 10.85;
        ctx.save();
        ctx.translate(x(pose.x), y(pose.z));
        ctx.fillStyle = colors[ship.side];
        if (sunk) {
            ctx.beginPath();
            ctx.moveTo(-5, -5);
            ctx.lineTo(5, 5);
            ctx.moveTo(5, -5);
            ctx.lineTo(-5, 5);
            ctx.stroke();
        } else {
            ctx.rotate(-pose.heading);
            ctx.beginPath();
            ctx.moveTo(0, 9);
            ctx.lineTo(-5, -6);
            ctx.lineTo(5, -6);
            ctx.fill();
        }
        ctx.restore();
        ctx.textAlign = 'center';
        ctx.font = '12px "PingFang SC", system-ui, sans-serif';
        ctx.fillText(displayText(sunk ? '胡德沉没处' : ship.name), x(pose.x), y(pose.z) + (ship.side === 'german' ? -14 : 20));
    }
    ctx.globalAlpha = 1;
}

function frame(now) {
    request = 0;
    const before = minute * screenSecondsPerMinute;
    if (playing) {
        if (lastFrame) minute = Math.min(endMinute, minute + Math.min(.25, (now - lastFrame) / 1000) * speed / screenSecondsPerMinute);
        lastFrame = now;
        if (minute >= endMinute) setPlaying(false);
    }
    updateInterface();
    const name = displayText(shotName());
    if (get('view-name').textContent !== name) get('view-name').textContent = name;
    if (mode === 'chart') drawChart();
    else scene?.render(minute, camera, selected);
    const until = minute * screenSecondsPerMinute;
    if (playing && until > before) {
        if (audible && !document.hidden) {
            for (const cue of scene?.soundCues ?? replayCues) {
                if (cue.time > until) break;
                if (cue.time > before || (includeStartingCue && cue.time === before))
                    sound.play(cue, mode === 'scene' ? scene?.soundPosition(cue) : null);
            }
        }
        includeStartingCue = false;
    }
    if (playing) invalidate();
}

function invalidate() {
    if (!request) request = requestAnimationFrame(frame);
}

function setMode(nextMode) {
    mode = nextMode;
    sceneView.setAttribute('aria-pressed', String(mode === 'scene'));
    chartView.setAttribute('aria-pressed', String(mode === 'chart'));
    sea.hidden = labels.hidden = mode === 'chart';
    chart.hidden = mode === 'scene';
    updateViewCaption();
}

function updateViewCaption() {
    const chartMode = mode === 'chart';
    get('view-name').textContent = shotName();
    get('view-hint').textContent = chartMode ? '舰距经过压缩' : camera === 'guns' ? '05:53 起可见炮身后坐' : camera === 'overview' ? '拖动转向 · 滚动缩放' : '舰上固定机位';
    cameraButtons.forEach(button => button.setAttribute('aria-pressed', String(!chartMode && !selected && button.dataset.camera === camera)));
    shipButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.ship === selected)));
    const inspectId = selected || (camera === 'guns' ? 'wales' : camera !== 'overview' ? camera : '');
    get('inspect').href = 'denmark-fleet.html' + (inspectId ? '#' + inspectId : '');
    get('inspect').textContent = inspectId ? '近看' + ships[inspectId].name + '模型 ↗' : '近看舰队模型 ↗';
    invalidate();
}

play.addEventListener('click', () => {
    if (minute >= endMinute) seek(0);
    setPlaying(!playing);
});
progress.addEventListener('input', () => seek(progress.valueAsNumber));
sceneView.addEventListener('click', () => setMode('scene'));
chartView.addEventListener('click', () => setMode('chart'));
cameraButtons.forEach(button => button.addEventListener('click', () => {
    selected = null;
    camera = button.dataset.camera;
    setMode('scene');
}));
shipButtons.forEach(button => button.addEventListener('click', () => {
    const id = button.dataset.ship;
    selected = selected === id ? null : id;
    camera = 'overview';
    updateViewCaption();
}));
get('sources-open').addEventListener('click', () => get('sources').showModal());

const fullscreen = get('fullscreen');
function updateFullscreenLabel() {
    const expanded = document.fullscreenElement === viewport || viewport.classList.contains('is-expanded');
    const label = expanded ? '退出全屏' : '全屏展示';
    fullscreen.setAttribute('aria-label', label);
    fullscreen.title = label;
}

fullscreen.addEventListener('click', async () => {
    if (viewport.classList.contains('is-expanded')) {
        viewport.classList.remove('is-expanded');
    } else if (document.fullscreenElement === viewport) {
        await document.exitFullscreen();
    } else {
        try {
            await viewport.requestFullscreen();
        } catch {
            viewport.classList.add('is-expanded');
        }
    }
    updateFullscreenLabel();
});
document.addEventListener('fullscreenchange', updateFullscreenLabel);
document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && viewport.classList.contains('is-expanded')) {
        viewport.classList.remove('is-expanded');
        updateFullscreenLabel();
    }
});
new ResizeObserver(invalidate).observe(viewport);
document.addEventListener('visibilitychange', () => {
    lastFrame = 0;
    syncSound();
    if (!document.hidden) invalidate();
});
document.addEventListener('fleetlanguagechange', invalidate);
window.addEventListener('pagehide', () => setPlaying(false));

function useChartFallback(message) {
    sceneView.disabled = true;
    cameraButtons.forEach(button => { button.disabled = true; });
    status.textContent = message;
    setMode('chart');
}

try {
    scene = await createScene(sea, labels, invalidate);
    sea.addEventListener('webglcontextlost', event => {
        event.preventDefault();
        status.hidden = false;
        useChartFallback('三维连接中断，已切换至示意海图。');
    });
    sea.addEventListener('webglcontextrestored', () => {
        sceneView.disabled = false;
        cameraButtons.forEach(button => { button.disabled = false; });
        status.hidden = true;
    });
    status.hidden = true;
    updateViewCaption();
} catch (error) {
    console.warn('Denmark Strait: WebGL scene unavailable', error);
    useChartFallback('三维场景不可用，已切换至示意海图。');
}

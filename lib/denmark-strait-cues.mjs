// Seconds on the edited replay, independent of the display refresh rate and playback speed.
export const screenSecondsPerMinute = 4;
const cues = [];
function add(time, kind, ship, variation = 0) {
    const cue = {time, kind, ship, variation};
    cues.push(cue);
    return cue;
}

// Sound and picture share these editorial cues. Their spacing is for the exhibition.
for (const [ship, first, last] of [
    ['hood', 12.18, 38.8], ['wales', 12.74, 49], ['eugen', 13.91, 49], ['bismarck', 14.63, 49],
]) {
    for (let i = 0, time = first; time < last; i++, time = first + i * 5.46) {
        const cannon = add(time, 'cannon', ship, i);
        const target = ship === 'hood' ? 'eugen' : ship === 'wales' ? 'bismarck'
            : time < (ship === 'eugen' ? 37 : 40) ? 'hood' : 'wales';
        // Attach the three narrative hits to the salvos that precede them.
        if (ship === 'eugen' && i === 2) cannon.impact = add(27.8, 'impact', 'hood');
        else if (ship === 'bismarck' && i === 4) cannon.impact = add(40, 'blastImpact', 'hood');
        else if (ship === 'bismarck' && i === 5) cannon.impact = add(45.1, 'impact', 'wales', 1);
        else cannon.impact = add(time + 1.65, 'waterImpact', target, i);
    }
}
export const replayCues = cues.sort((a, b) => a.time - b.time);

export function recoilAt(age) {
    if (age <= 0 || age >= .78) return 0;
    if (age < .10) return Math.sin(age / .10 * Math.PI / 2);
    const t = (age - .10) / .68;
    return 1 - t * t * (3 - 2 * t);
}

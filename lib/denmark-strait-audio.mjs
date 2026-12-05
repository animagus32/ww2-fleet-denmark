import {buildFleetSamples} from './fleet-sound-bank.mjs';

export function createReplaySound(sea, unavailable) {
    let ctx, samples, bus, active = false, generation = 0;
    const shots = new Set();
    const gain = {cannon: .83, waterImpact: .61, impact: .67, blastImpact: 1};
    sea.volume = .35;

    function setActive(value) {
        if (active === value) return;
        active = value;
        const token = ++generation;
        if (!active) {
            sea.pause();
            for (const source of shots) source.stop();
            shots.clear();
            return;
        }
        const failed = () => { if (token === generation && active) unavailable(); };
        try {
            // Both playback requests originate in the play/unmute gesture.
            sea.play().catch(failed);
            if (!ctx) {
                const Audio = window.AudioContext || window.webkitAudioContext;
                ctx = new Audio();
                bus = ctx.createDynamicsCompressor();
                bus.threshold.value = -13;
                bus.ratio.value = 5;
                bus.connect(ctx.destination);
            }
            ctx.resume().catch(failed);
            samples ||= buildFleetSamples(ctx, Object.keys(gain));
        } catch { failed(); }
    }

    function play(cue, spatial) {
        if (!active || ctx?.state !== 'running' || !samples) return;
        const source = ctx.createBufferSource();
        const volume = ctx.createGain();
        const pan = ctx.createStereoPanner();
        const filter = ctx.createBiquadFilter();
        filter.type = 'lowpass';
        filter.frequency.value = spatial?.cutoff ?? 6500;
        source.buffer = samples[cue.kind];
        source.playbackRate.value = .96 + (cue.variation % 3) * .035;
        volume.gain.value = gain[cue.kind] * (spatial?.level ?? .76);
        pan.pan.value = spatial?.pan ?? 0;
        source.connect(filter).connect(volume).connect(pan).connect(bus);
        shots.add(source);
        source.onended = () => {
            shots.delete(source);
            source.disconnect(); filter.disconnect(); volume.disconnect(); pan.disconnect();
        };
        source.start();
    }
    return {setActive, play};
}

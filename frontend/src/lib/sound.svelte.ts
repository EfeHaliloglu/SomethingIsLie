const STORAGE_KEY = 'gy-sound';
const MASTER_GAIN = 0.22; // ≤ 0.25 cap for quiet paper/mechanical feel
const MIN_TICK_INTERVAL_MS = 85; // ~11.8 Hz max (≤ 12/s)
const INK_FADE_OUT_SEC = 0.075; // fades out within 80 ms

export const soundState = $state<{ enabled: boolean }>({
	enabled: false
});

interface ActiveInkStream {
	source: AudioBufferSourceNode;
	lfo: OscillatorNode;
	lfoGain: GainNode;
	filter: BiquadFilterNode;
	gain: GainNode;
}

let audioCtx: AudioContext | null = null;
let masterGain: GainNode | null = null;
let noiseBuffer: AudioBuffer | null = null;
let activeInk: ActiveInkStream | null = null;
let lastTickAt = 0;

function getAudioContextConstructor(): typeof AudioContext | null {
	if (typeof window === 'undefined') return null;
	const win = window as typeof window & {
		AudioContext?: typeof AudioContext;
		webkitAudioContext?: typeof AudioContext;
	};
	return win.AudioContext ?? win.webkitAudioContext ?? null;
}

function ensureContext(): AudioContext | null {
	if (!soundState.enabled || typeof window === 'undefined') return null;

	if (!audioCtx) {
		const Ctor = getAudioContextConstructor();
		if (!Ctor) return null;
		try {
			audioCtx = new Ctor();
			masterGain = audioCtx.createGain();
			masterGain.gain.value = MASTER_GAIN;
			masterGain.connect(audioCtx.destination);
		} catch {
			audioCtx = null;
			masterGain = null;
			return null;
		}
	}

	if (audioCtx.state === 'suspended') {
		void audioCtx.resume().catch(() => {
			// Autoplay policy may block until next user gesture
		});
	}

	return audioCtx;
}

function getNoiseBuffer(ctx: AudioContext): AudioBuffer {
	if (noiseBuffer && noiseBuffer.sampleRate === ctx.sampleRate) {
		return noiseBuffer;
	}
	const length = Math.max(1, Math.floor(ctx.sampleRate * 1.5));
	const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
	const data = buffer.getChannelData(0);
	for (let i = 0; i < length; i++) {
		data[i] = Math.random() * 2 - 1;
	}
	noiseBuffer = buffer;
	return buffer;
}

export function initSound(): () => void {
	if (typeof window === 'undefined') return () => {};

	let saved: string | null = null;
	try {
		saved = window.localStorage.getItem(STORAGE_KEY);
	} catch {
		saved = null;
	}

	soundState.enabled = saved === 'on';

	const onVisibilityChange = () => {
		if (document.hidden || document.visibilityState === 'hidden') {
			stopInk();
		}
	};

	document.addEventListener('visibilitychange', onVisibilityChange);
	return () => {
		document.removeEventListener('visibilitychange', onVisibilityChange);
		stopInk();
	};
}

export function setSound(on: boolean): void {
	soundState.enabled = on;
	if (!on) {
		stopInk();
	}
	if (typeof window === 'undefined') return;
	try {
		window.localStorage.setItem(STORAGE_KEY, on ? 'on' : 'off');
	} catch {
		// ignore storage errors
	}
}

export function toggleSound(): void {
	const next = !soundState.enabled;
	setSound(next);
	if (next) {
		playToggle();
	}
}

/** Short confirmation click when enabling sound. */
export function playToggle(): void {
	if (!soundState.enabled) return;
	const ctx = ensureContext();
	if (!ctx || !masterGain) return;

	try {
		const now = ctx.currentTime;

		// Subtle mechanical detent tone
		const osc = ctx.createOscillator();
		const oscGain = ctx.createGain();
		osc.type = 'triangle';
		osc.frequency.setValueAtTime(1050, now);
		osc.frequency.exponentialRampToValueAtTime(520, now + 0.022);

		oscGain.gain.setValueAtTime(0.0001, now);
		oscGain.gain.linearRampToValueAtTime(0.45, now + 0.002);
		oscGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.026);

		osc.connect(oscGain);
		oscGain.connect(masterGain);
		osc.start(now);
		osc.stop(now + 0.03);

		// Tiny highpass paper/switch transient
		const noise = ctx.createBufferSource();
		noise.buffer = getNoiseBuffer(ctx);
		const hp = ctx.createBiquadFilter();
		hp.type = 'highpass';
		hp.frequency.setValueAtTime(2600, now);
		const nGain = ctx.createGain();
		nGain.gain.setValueAtTime(0.0001, now);
		nGain.gain.linearRampToValueAtTime(0.32, now + 0.002);
		nGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.018);

		noise.connect(hp);
		hp.connect(nGain);
		nGain.connect(masterGain);
		const offset = Math.random() * 0.8;
		noise.start(now, offset, 0.024);
	} catch {
		// Ignore WebAudio scheduling errors
	}
}

/** Crisp polygraph needle tick (~15-25 ms, highpass noise click), capped at ~12 Hz. */
export function playTick(): void {
	if (!soundState.enabled) return;

	const nowMs = typeof performance !== 'undefined' ? performance.now() : Date.now();
	if (nowMs - lastTickAt < MIN_TICK_INTERVAL_MS) return;
	lastTickAt = nowMs;

	const ctx = ensureContext();
	if (!ctx || !masterGain) return;

	try {
		const now = ctx.currentTime;
		const duration = 0.016 + Math.random() * 0.008; // 16-24 ms

		const noise = ctx.createBufferSource();
		noise.buffer = getNoiseBuffer(ctx);

		const filter = ctx.createBiquadFilter();
		filter.type = 'highpass';
		filter.frequency.setValueAtTime(2200 + (Math.random() - 0.5) * 400, now);
		filter.Q.setValueAtTime(1.6, now);

		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0.0001, now);
		gain.gain.linearRampToValueAtTime(0.5, now + 0.002);
		gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

		noise.connect(filter);
		filter.connect(gain);
		gain.connect(masterGain);

		const offset = Math.random() * 1.1;
		noise.start(now, offset, duration + 0.005);
	} catch {
		// Ignore WebAudio scheduling errors
	}
}

/** Starts a single low-level filtered ink-flow hiss while pouring. */
export function startInk(): void {
	if (!soundState.enabled) return;
	if (activeInk) return;

	const ctx = ensureContext();
	if (!ctx || !masterGain) return;

	try {
		const now = ctx.currentTime;

		const source = ctx.createBufferSource();
		source.buffer = getNoiseBuffer(ctx);
		source.loop = true;

		const filter = ctx.createBiquadFilter();
		filter.type = 'bandpass';
		filter.frequency.setValueAtTime(720, now);
		filter.Q.setValueAtTime(1.3, now);

		// Slow gentle modulation for organic ink flow texture
		const lfo = ctx.createOscillator();
		const lfoGain = ctx.createGain();
		lfo.type = 'sine';
		lfo.frequency.setValueAtTime(1.5, now);
		lfoGain.gain.setValueAtTime(160, now);
		lfo.connect(lfoGain);
		lfoGain.connect(filter.frequency);

		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0.0001, now);
		gain.gain.linearRampToValueAtTime(0.3, now + 0.06);

		source.connect(filter);
		filter.connect(gain);
		gain.connect(masterGain);

		source.start(now, Math.random() * 0.9);
		lfo.start(now);

		activeInk = { source, lfo, lfoGain, filter, gain };
	} catch {
		activeInk = null;
	}
}

/** Fades out the active ink-flow stream within 80 ms. No-op if not streaming. */
export function stopInk(): void {
	const stream = activeInk;
	if (!stream) return;
	activeInk = null;

	const ctx = audioCtx;
	if (!ctx) return;

	try {
		const now = ctx.currentTime;
		const currentVal = Math.max(0.0001, stream.gain.gain.value);
		stream.gain.gain.cancelScheduledValues(now);
		stream.gain.gain.setValueAtTime(currentVal, now);
		stream.gain.gain.exponentialRampToValueAtTime(0.0001, now + INK_FADE_OUT_SEC);

		const stopAt = now + INK_FADE_OUT_SEC + 0.005;
		stream.source.onended = () => {
			try {
				stream.source.disconnect();
				stream.lfo.disconnect();
				stream.lfoGain.disconnect();
				stream.filter.disconnect();
				stream.gain.disconnect();
			} catch {
				// already disconnected
			}
		};
		stream.source.stop(stopAt);
		stream.lfo.stop(stopAt);
	} catch {
		try {
			stream.source.stop();
			stream.lfo.stop();
		} catch {
			// already stopped
		}
	}
}

/** Rubber stamp thud + short paper slap (~180-220 ms). */
export function playStamp(): void {
	if (!soundState.enabled) return;
	const ctx = ensureContext();
	if (!ctx || !masterGain) return;

	try {
		const now = ctx.currentTime;

		// Low-frequency rubber thud ("tok")
		const osc = ctx.createOscillator();
		const oscFilter = ctx.createBiquadFilter();
		const oscGain = ctx.createGain();
		osc.type = 'triangle';
		osc.frequency.setValueAtTime(145, now);
		osc.frequency.exponentialRampToValueAtTime(44, now + 0.14);

		oscFilter.type = 'lowpass';
		oscFilter.frequency.setValueAtTime(320, now);

		oscGain.gain.setValueAtTime(0.0001, now);
		oscGain.gain.linearRampToValueAtTime(0.9, now + 0.005);
		oscGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.21);

		osc.connect(oscFilter);
		oscFilter.connect(oscGain);
		oscGain.connect(masterGain);
		osc.start(now);
		osc.stop(now + 0.22);

		// Short paper impact slap
		const slap = ctx.createBufferSource();
		slap.buffer = getNoiseBuffer(ctx);
		const slapFilter = ctx.createBiquadFilter();
		slapFilter.type = 'bandpass';
		slapFilter.frequency.setValueAtTime(1150, now);
		slapFilter.Q.setValueAtTime(0.9, now);

		const slapGain = ctx.createGain();
		slapGain.gain.setValueAtTime(0.0001, now);
		slapGain.gain.linearRampToValueAtTime(0.5, now + 0.004);
		slapGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.095);

		slap.connect(slapFilter);
		slapFilter.connect(slapGain);
		slapGain.connect(masterGain);
		slap.start(now, Math.random() * 0.9, 0.11);
	} catch {
		// Ignore WebAudio scheduling errors
	}
}

/** Paper tearing (~400 ms, bandpass noise with irregular amplitude). */
export function playTear(): void {
	if (!soundState.enabled) return;
	const ctx = ensureContext();
	if (!ctx || !masterGain) return;

	try {
		const now = ctx.currentTime;
		const totalDur = 0.42;

		const noise = ctx.createBufferSource();
		noise.buffer = getNoiseBuffer(ctx);

		const bp = ctx.createBiquadFilter();
		bp.type = 'bandpass';
		bp.Q.setValueAtTime(1.5, now);
		bp.frequency.setValueAtTime(1250, now);
		bp.frequency.linearRampToValueAtTime(2250, now + 0.16);
		bp.frequency.linearRampToValueAtTime(1750, now + 0.29);
		bp.frequency.linearRampToValueAtTime(980, now + totalDur);

		// Irregular jagged fiber-rip gain contour
		const gain = ctx.createGain();
		gain.gain.setValueAtTime(0.0001, now);
		gain.gain.linearRampToValueAtTime(0.55, now + 0.025);
		gain.gain.linearRampToValueAtTime(0.24, now + 0.075);
		gain.gain.linearRampToValueAtTime(0.68, now + 0.13);
		gain.gain.linearRampToValueAtTime(0.32, now + 0.19);
		gain.gain.linearRampToValueAtTime(0.72, now + 0.255);
		gain.gain.linearRampToValueAtTime(0.28, now + 0.32);
		gain.gain.linearRampToValueAtTime(0.42, now + 0.36);
		gain.gain.exponentialRampToValueAtTime(0.0001, now + totalDur);

		noise.connect(bp);
		bp.connect(gain);
		gain.connect(masterGain);

		noise.start(now, Math.random() * 0.7, totalDur + 0.02);
	} catch {
		// Ignore WebAudio scheduling errors
	}
}

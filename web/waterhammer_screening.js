// Three-band water hammer screening: a port of waterhammer/screening.py (SI units).
// Needs web/waterhammer.js. Devices, ratings and rule are injected by build_waterhammer_page.py;
// web/check_screening_js.py compares this with the Python.
"use strict";
(function (root) {
  const W = typeof module !== "undefined" && module.exports ? require("./waterhammer.js") : root.WaterHammer;
  const S = /*SCREENING*/null;
  const R = S.rule;

  const pressureRating = (pipe, t) => W.interp(S.ratings[pipe.mat.name], t);
  const bar = (p) => (p / 1e5).toFixed(1) + " bar";

  function waveSpeedWithGas(pipe, t, pAbs, gas) {
    if (!(gas >= 0 && gas < 0.1)) throw new Error("The gas fraction must be from 0 to 0.1.");
    const a0 = W.waveSpeed(pipe, t), rho = W.waterDensity(t);
    return 1 / Math.sqrt(1 / (a0 * a0) + rho * gas / pAbs);
  }

  function bisect(ok, good, bad, steps = 14) {
    for (let i = 0; i < steps; i++) {
      const mid = (good + bad) / 2;
      if (ok(mid)) good = mid; else bad = mid;
    }
    return good;
  }

  // c: {pipe (from WaterHammer.makePipe), length m, velocity m/s, staticPressure Pa gauge, temperature C,
  //     device, customClosureTime s, rating Pa or null, surgeLimit Pa, gasFraction, fixtureUnits}
  function screen(c0) {
    const c = Object.assign({ rating: null, surgeLimit: R.surgeLimit, gasFraction: 0, fixtureUnits: 1 }, c0);
    const device = S.devices[c.device];
    if (!device) throw new Error("Choose a closing valve.");
    if (c.device === "custom" && !(c.customClosureTime >= 0 && c.customClosureTime <= 60)) throw new Error("Enter a closure time from 0 to 60,000 ms.");
    for (const [k, name] of [["length", "length"], ["velocity", "flow"], ["staticPressure", "rest pressure"], ["surgeLimit", "allowed rise"]])
      if (!(Number.isFinite(c[k]) && c[k] > 0)) throw new Error("The " + name + " must be more than zero.");
    if (!(c.temperature > 0 && c.temperature < 100)) throw new Error("The temperature must be between 0 and 100 °C.");

    const t = c.temperature, rho = W.waterDensity(t), ps = c.staticPressure, v = c.velocity;
    const a = waveSpeedWithGas(c.pipe, t, ps + W.P_ATM, c.gasFraction), factor = a / W.waveSpeed(c.pipe, t);
    const rating = c.rating === null ? pressureRating(c.pipe, t) : c.rating;
    const vapour = W.waterVapourPressure(t) - W.P_ATM;
    if (!(rating > ps)) throw new Error("The rest pressure is already at or above the system’s pressure rating.");
    const allowed = Math.min(c.surgeLimit, rating - ps);

    const simulate = (vel, tc, keep = false) =>
      W.simulateMoc(c.pipe, c.length, vel * c.pipe.area, ps, t, tc, "anchored", 20, 6, keep, factor);
    const surgeOf = (vel, tc, moc) => {
      const closed = tc <= 2 * c.length / a ? rho * a * vel : 2 * rho * c.length * vel / tc;
      return Math.max(closed, moc.peakGaugePa - ps);
    };
    const passes = (vel, tc) => { const m = simulate(vel, tc); return surgeOf(vel, tc, m) <= allowed && m.minGaugePa > vapour; };

    const custom = c.device === "custom";
    const brisk = custom ? c.customClosureTime : device.brisk, typical = custom ? brisk : device.typical;
    const moc = simulate(v, brisk, true), surge = surgeOf(v, brisk, moc);
    const typicalSurge = typical === brisk ? surge : surgeOf(v, typical, simulate(v, typical));
    const peak = ps + surge, separation = moc.minGaugePa <= vapour;

    let velocityAllowed = v, closureNeeded = brisk, band = "none";
    if (!(surge <= allowed && !separation)) {
      velocityAllowed = bisect((x) => passes(x, brisk), 0, v);
      const slow = R.practicalClosure;
      closureNeeded = passes(v, slow) ? bisect((x) => passes(v, x), slow, brisk) : Infinity;
      const modest = velocityAllowed >= R.minVelocityFraction * v;
      const slower = device.can_be_slowed && closureNeeded <= slow && peak <= rating;
      band = modest || slower ? "reduce" : "arrester";
    }

    const ms = (x) => (x * 1e3).toFixed(0) + " ms";
    const closing = brisk ? "closing in " + ms(brisk) : "stopping the flow at once";
    let reasons;
    if (band === "none") {
      reasons = [`With the valve ${closing}, the pressure rises ${bar(surge)}, within the ${bar(allowed)} allowed.`,
        `The peak of ${bar(peak)} is below the system's ${bar(rating)} rating.`];
    } else {
      reasons = [`With the valve ${closing}, the pressure rises ${bar(surge)}; ${bar(allowed)} is allowed.`];
      if (peak > rating) reasons.push(`The peak of ${bar(peak)} is above the system's ${bar(rating)} rating.`);
      if (separation) reasons.push("The low-pressure wave that follows would reach the water's vapour pressure, so the water column could part and slam back together.");
      if (typical > brisk) reasons.push(`At a more typical ${ms(typical)} the rise would be ${bar(typicalSurge)}.`);
      const cut = `${v.toFixed(2)} to ${velocityAllowed.toFixed(2)} m/s`;
      if (velocityAllowed >= R.minVelocityFraction * v) reasons.push(`Cutting the velocity from ${cut}, with a larger pipe or a flow limiter, brings it within the limit.`);
      else if (band === "arrester") reasons.push(`The velocity would have to fall from ${cut}, which is too large a cut to rely on.`);
      if (band === "reduce" && device.can_be_slowed && peak <= rating && Number.isFinite(closureNeeded))
        reasons.push(`A fitting that shuts off the flow over at least ${ms(closureNeeded)} also brings it within the limit.`);
      if (band === "arrester" && !device.can_be_slowed) reasons.push("The valve closes itself, so gentler use cannot be relied on.");
      else if (band === "arrester" && peak > rating) reasons.push("Gentle use cannot be relied on when a brisk closure would exceed the rating.");
    }

    const gasText = c.gasFraction ? `${+(c.gasFraction * 100).toPrecision(2)}% free gas.` : "no free gas, which gives the highest wave speed.";
    const assumptions = [
      `The valve's opening shrinks steadily to nothing in ${ms(brisk)}. ${device.basis}`,
      "One straight pipe of one size, held along its length, from a point of steady pressure to the valve.",
      `Water at ${t.toFixed(0)} °C with ${gasText}`,
      `A rise of ${bar(c.surgeLimit)} above rest pressure is acceptable, and the peak must stay below ${bar(rating)}.`,
      "Friction is steady, the pipe wall is elastic, and branches, hoses and other valves are left out.",
    ];
    const specialist = [];
    if (device.pumped) specialist.push("A pump stopping needs a surge analysis with the pump's run-down and check valve.");
    if (c.length > R.longRun) specialist.push(`The run is long: over ${R.longRun.toFixed(0)} m.`);
    if (ps > R.tallStatic) specialist.push(`The static pressure is over ${bar(R.tallStatic)}, which suggests a tall building or a boosted supply.`);

    let arrester = null;
    if (band === "arrester") {
      let i = S.pdi.findIndex(([, top]) => c.fixtureUnits <= top);
      let notes = i >= 0 ? [`PDI class for a branch of up to ${S.pdi[i][1]} fixture units`] : [];
      if (i >= 0 && ps > R.pdiHighPressure) { i++; notes.push("one size up because the supply is above 4.5 bar"); }
      if (i >= 0 && c.length > R.pdiShortBranch) { i++; notes.push("one size up because the run is longer than 6 m; check the long-run table in PDI-WH 201"); }
      const size = i >= 0 && i < S.pdi.length ? S.pdi[i][0] : "";
      if (!size) notes = ["Beyond the PDI size classes used here: ask the maker to size it"];
      arrester = { sizeClass: size, gasVolume: W.arresterVolume(rho, c.pipe.area, c.length, v, ps, allowed),
        position: "On the run at the closing valve, as close to it as possible, where it can be reached and replaced",
        note: notes.join("; ") + "." };
    }
    return { band, headline: { none: "No device needed", reduce: "Reduce the velocity or use a slower-closing fitting", arrester: "Fit a water hammer arrester" }[band],
      reasons, assumptions, specialist, waveSpeed: a, period: 2 * c.length / a, closureTime: brisk, suddenSurge: rho * a * v,
      surge, typicalSurge, peakPressure: peak, minimumPressure: moc.minGaugePa, rating, allowed, vapour, columnSeparation: separation,
      velocityAllowed, closureTimeNeeded: closureNeeded, arrester, trace: { t: moc.times, p: moc.valveP } };
  }

  const api = { screen, pressureRating, waveSpeedWithGas, DEVICES: S.devices, RULE: R };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.HammerScreening = api;
})(typeof window !== "undefined" ? window : globalThis);

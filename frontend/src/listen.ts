// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { boot } from "@/data/boot";
import { type Timer, player } from "@/data/player";
import { __ } from "@/data/translate";

/** Who sees that a person listens: the same words in the sheet Listen and in You. */
export const getOrigin = () => __("The sound comes from openbible.com, which sees the chapter that you play.");

/** What went wrong, or "". */
export const getProblem = (): string => (player.problem === "signal" ? __("Listening needs a signal.") : player.problem ? __("This recording did not load") : "");

/** Such as "2:10". */
export const getClock = (second: number): string => `${Math.floor(second / 60)}:${String(Math.floor(second % 60)).padStart(2, "0")}`;

const count = (number: number, unit: "minute" | "second") => new Intl.NumberFormat(boot.lang, { style: "unit", unit, unitDisplay: "long" }).format(number);

/** Such as "2 minutes 10 seconds", for whoever hears it. */
export const getDuration = (second: number): string => `${count(Math.floor(second / 60), "minute")} ${count(Math.floor(second % 60), "second")}`;

export const getSpeedName = (speed: number): string => `${speed.toLocaleString(boot.lang)}×`;

export const getTimerName = (timer: Timer): string => (timer === "chapter" ? __("End of the chapter") : timer ? count(timer, "minute") : __("Off"));

/** Such as "10:45 PM". */
export const getTime = (milliseconds: number): string => new Date(milliseconds).toLocaleTimeString(boot.lang, { hour: "numeric", minute: "2-digit" });

// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { boot } from "@/data/boot";
import type { Plan } from "@/data/readings";
import { __ } from "@/data/translate";

/** A plan that a person made has a UUID as its name, and nobody translates its words. */
const isShipped = ({ name }: Pick<Plan, "name">) => name.length !== 36;

export const getTitle = (plan: Pick<Plan, "name" | "title">): string => (isShipped(plan) ? __(plan.title) : plan.title);
export const getAbout = (plan: Pick<Plan, "name" | "about">): string => (isShipped(plan) ? __(plan.about) : plan.about);

/** Such as "Day 12" or "Week 3". */
export const getStepName = ({ pace }: Pick<Plan, "pace">, step: number): string => (pace === "Week" ? __("Week {0}", [step]) : __("Day {0}", [step]));

export const getPlanAddress = (name: string): string => `${window.location.origin}/read/plan/${name}`;

/** Such as "7:00 AM". */
export const getHour = (hour: number): string => new Date(2026, 0, 1, hour).toLocaleTimeString(boot.lang, { hour: "numeric", minute: "2-digit" });

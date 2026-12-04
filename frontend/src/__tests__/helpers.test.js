import { describe, expect, it } from "vitest";
import { companyInitials, nameHash, nextDay, planToIcs, shuffle } from "../lib/helpers.js";

describe("companyInitials", () => {
  it("takes the first letters of two words", () => {
    expect(companyInitials("Wits Innovation Lab")).toBe("WI");
    expect(companyInitials("tires-easy.com")).toBe("TE");
    expect(companyInitials("Accenture")).toBe("AC");
    expect(companyInitials("")).toBe("?");
  });
  it("gives the same colour to the same name", () => {
    expect(nameHash("Acme")).toBe(nameHash("Acme"));
    expect(nameHash("Acme")).not.toBe(nameHash("Beta"));
  });
});

describe("shuffle", () => {
  it("keeps every item and is stable for a seed", () => {
    const list = [1, 2, 3, 4, 5, 6, 7, 8];
    const a = shuffle(list, 3);
    expect([...a].sort((x, y) => x - y)).toEqual(list);
    expect(shuffle(list, 3)).toEqual(a);
    expect(shuffle(list, 4)).not.toEqual(a);
    expect(list).toEqual([1, 2, 3, 4, 5, 6, 7, 8]); // input untouched
  });
});

describe("calendar file", () => {
  it("ends an all-day event on the next day, whatever the time zone", () => {
    expect(nextDay("2026-11-30")).toBe("20261201");
    expect(nextDay("2026-12-31")).toBe("20270101");
  });
  it("has one event per week with the skills in the title", () => {
    const plan = {
      family: "data_analysis",
      weeks: [
        { week: 1, starts: "2026-11-30", hours: 6, items: [{ skill: "Tableau", hours: 6, part: 1, parts: 2, tasks: ["Read docs", "Build a dashboard"] }] },
        { week: 2, starts: "2026-12-07", hours: 6, items: [{ skill: "Tableau", hours: 6, part: 2, parts: 2, tasks: ["Build a dashboard"] }] },
      ],
    };
    const ics = planToIcs(plan, "Data Analysis", new Date("2026-12-04T10:00:00Z"));
    expect(ics.match(/BEGIN:VEVENT/g)).toHaveLength(2);
    expect(ics).toContain("SUMMARY:CareerAI week 1: Tableau");
    expect(ics).toContain("DTSTART;VALUE=DATE:20261130\r\nDTEND;VALUE=DATE:20261201");
    expect(ics).toContain("DESCRIPTION:Data Analysis study plan\\, 6 hours this week.");
    expect(ics.startsWith("BEGIN:VCALENDAR") && ics.endsWith("END:VCALENDAR")).toBe(true);
  });
});

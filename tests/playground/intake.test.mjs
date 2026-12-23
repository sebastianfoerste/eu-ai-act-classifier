import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { UNKNOWN, answerError, answersToProfile, askedQuestions, compactProfile, describeAnswer, droppedFields, isAnswered, isIsoDate, isNumber, profileToAnswers, readField } from "../../docs/playground/intake.mjs";

const read = path => JSON.parse(readFileSync(new URL(path, import.meta.url), "utf8"));
const definition = read("../../docs/playground/intake.json");
const samples = read("../../docs/playground/samples.json");
const { cases } = read("./intake-fixtures.json");

test("asks, skips and blocks exactly as the Python interpreter does", () => {
  for (const [key, expected] of Object.entries(cases)) {
    const { profile, asked, blocked, missing } = answersToProfile(definition, expected.answers);
    assert.deepEqual(missing, expected.missing, key);
    assert.deepEqual(asked, expected.asked, key);
    assert.deepEqual(blocked, expected.blocked, key);
    assert.deepEqual(profile, expected.profile, key);
  }
});

test("round-trips every bundled example", () => {
  for (const [key, example] of Object.entries(samples.profiles)) {
    const answers = profileToAnswers(definition, example);
    assert.deepEqual(answers, cases[key].answers, key);
    const { profile, blocked } = answersToProfile(definition, answers);
    assert.deepEqual(blocked, [], key);
    const compact = compactProfile(definition, profile);
    assert.deepEqual(profileToAnswers(definition, compact), answers, key);
    for (const [field, value] of Object.entries(example)) {
      if (field === "derogation") for (const [flag, set] of Object.entries(value)) assert.equal(profile.derogation[flag], set, key);
      else assert.deepEqual(profile[field], value, `${key}.${field}`);
    }
  }
});

test("never turns I don't know into false or drops the field", () => {
  const base = profileToAnswers(definition, samples.profiles.credit_scoring);
  for (const question of definition.questions) {
    if (!question.unknown) continue;
    const answers = { ...base, [question.id]: UNKNOWN };
    const { profile, asked, blocked } = answersToProfile(definition, answers);
    if (!asked.includes(question.id)) continue;
    if (question.unknown === "block") {
      assert.ok(blocked.includes(question.id), question.id);
    } else {
      assert.notEqual(question.unknown.value, false, question.id);
      const field = question.field.split(".");
      assert.ok(field[0] in profile, question.id);
    }
  }
});

test("missing answers are reported, not defaulted", () => {
  const { missing, blocked } = answersToProfile(definition, {});
  assert.ok(missing.includes("system"));
  assert.ok(missing.includes("roles"));
  assert.deepEqual(blocked, []);
});

test("an earlier answer changes which questions follow", () => {
  const answers = profileToAnswers(definition, samples.profiles.credit_scoring);
  const ids = () => askedQuestions(definition, answers).map(q => q.id);
  assert.ok(ids().includes("prohibited_practices"));
  answers.is_ai_system = "no";
  assert.ok(!ids().includes("prohibited_practices"));
  assert.ok(!ids().includes("annex_iii_area"));
});

test("validates dates, numbers and required fields with plain messages", () => {
  const system = definition.questions.find(q => q.id === "system");
  const dates = definition.questions.find(q => q.id === "dates");
  const flops = definition.questions.find(q => q.id === "training_flops");
  assert.match(answerError(system, { name: " " }), /system name/);
  assert.match(answerError(dates, { placing_on_market_date: "01.03.2026" }), /YYYY-MM-DD/);
  assert.equal(answerError(dates, { placing_on_market_date: "2026-03-01" }), "");
  assert.equal(isIsoDate("2026-02-30"), false);
  assert.match(answerError(flops, "lots"), /number/);
  assert.equal(answerError(flops, "2e25"), "");
});

test("an unstated enterprise size opens as I don't know and writes null", () => {
  const question = definition.questions.find(q => q.id === "enterprise_size");
  assert.equal(question.wording_only, true);
  const provider = { name: "x", annex_iii_area: "III.4.a" };
  const answers = profileToAnswers(definition, provider);
  assert.equal(answers.enterprise_size, UNKNOWN);
  assert.equal(profileToAnswers(definition, { ...provider, enterprise_size: "smc" }).enterprise_size, "smc");
  assert.ok(askedQuestions(definition, answers).some(q => q.id === "enterprise_size"));
  // Not asked of a deployer, nor of a Section B product without an Annex III area.
  const asked = profile => askedQuestions(definition, profileToAnswers(definition, profile)).some(q => q.id === "enterprise_size");
  assert.equal(asked({ ...provider, roles: ["deployer"] }), false);
  assert.equal(asked({ name: "x", annex_i_safety_component: true, annex_i_third_party_assessment: true, annex_i_legislation: "I.B.21" }), false);
  assert.equal(asked({ name: "x", annex_i_safety_component: true, annex_i_third_party_assessment: true, annex_i_legislation: "I.A.11" }), true);
});

test("check-answers text says what an unknown answer does", () => {
  const roles = definition.questions.find(q => q.id === "roles");
  const annex = definition.questions.find(q => q.id === "annex_iii_area");
  assert.match(describeAnswer(definition, roles, UNKNOWN), /counsel must answer/);
  assert.match(describeAnswer(definition, annex, UNKNOWN), /III\.unsure.*review/);
  assert.match(describeAnswer(definition, annex, "III.5.b"), /^Annex III\(5\)\(b\): Creditworthiness/);
});

test("every recorded unknown says it routes the result to review, unless only wording depends on it", () => {
  for (const question of definition.questions) {
    if (!question.unknown || question.unknown === "block") continue;
    if (question.wording_only) {
      // The answer never changes the tier or the result (tests/test_intake.py), so the
      // text must not claim a review it does not cause.
      assert.equal(question.unknown.value, null, question.id);
      assert.match(describeAnswer(definition, question, UNKNOWN), /not stated \(null\); only the wording/, question.id);
      assert.doesNotMatch(describeAnswer(definition, question, UNKNOWN), /review/, question.id);
    } else {
      assert.match(describeAnswer(definition, question, UNKNOWN), /routed to review/, question.id);
    }
    // Equal to the default only for a conditional null that fails closed where asked.
    if (question.unknown.value === readField(definition.defaults, question.field)) {
      assert.ok(question.unknown.value === null && question.show_if, question.id);
    }
  }
});

test("a model-default null opens as I don't know only where that answer writes null", () => {
  for (const profile of Object.values(samples.profiles)) {
    const answers = profileToAnswers(definition, profile);
    for (const question of definition.questions) {
      if (answers[question.id] === UNKNOWN) assert.equal(question.unknown?.value, null, question.id);
    }
    // No bundled example gives a date, so the Art. 111(2) change question is not asked.
    assert.ok(!askedQuestions(definition, answers).some(q => q.id === "significant_change"));
  }
});

test("the change question is asked only before the Chapter III date", () => {
  const ask = profile => askedQuestions(definition, profileToAnswers(definition, profile)).some(q => q.id === "significant_change");
  const annexIII = { name: "x", annex_iii_area: "III.4.a" };
  assert.equal(ask({ ...annexIII, placing_on_market_date: "2027-12-01" }), true);
  assert.equal(ask({ ...annexIII, putting_into_service_date: "2027-12-01" }), true);
  assert.equal(ask({ ...annexIII, placing_on_market_date: "2027-12-02" }), false);
  assert.equal(ask(annexIII), false);
  assert.equal(ask({ ...annexIII, prohibited_practices: ["5.1.c"], placing_on_market_date: "2025-01-01" }), false);
  const annexI = { name: "x", annex_i_safety_component: true, annex_i_third_party_assessment: true, annex_i_legislation: "I.A.11" };
  assert.equal(ask({ ...annexI, placing_on_market_date: "2028-01-01" }), true);
  assert.equal(ask({ ...annexI, annex_i_legislation: "I.B.21", placing_on_market_date: "2028-01-01" }), false);
});

test("opening a profile reports values the questions would drop", () => {
  const none = { skipped: [], unsupported: [] };
  for (const profile of Object.values(samples.profiles)) assert.deepEqual(droppedFields(definition, profile), none);
  const skipped = { name: "x", annex_iii_area: "III.4.a", derogation: { performs_profiling: true, narrow_procedural_task: true } };
  assert.deepEqual(droppedFields(definition, skipped), { skipped: ["derogation.narrow_procedural_task"], unsupported: [] });
  assert.deepEqual(droppedFields(definition, { name: "  padded  " }), none);
  // A public-authority status saved for a high-risk provider before the question
  // was narrowed to the deployer role; a deployer still carries it.
  for (const status of [true, false]) {
    const provider = { name: "x", annex_iii_area: "III.5.b", deployer_public_authority: status };
    assert.deepEqual(droppedFields(definition, provider), { skipped: ["deployer_public_authority"], unsupported: [] });
    assert.deepEqual(droppedFields(definition, { ...provider, roles: ["provider", "deployer"] }), none);
  }
  // Asked, but not expressible as an answer: a cause other than skipping.
  assert.deepEqual(droppedFields(definition, { name: "x", roles: [] }), { skipped: [], unsupported: ["roles"] });
  assert.deepEqual(droppedFields(definition, { name: "x", annex_iii_area: "III.9" }), { skipped: [], unsupported: ["annex_iii_area"] });
});

test("a single question without a none option does not accept none", () => {
  const act = definition.questions.find(q => q.id === "annex_i_legislation");
  assert.equal(act.none_label, undefined);
  assert.equal(isAnswered(act, "none"), false);
  assert.equal(isAnswered(act, "I.B.21"), true);
  const route = { name: "x", annex_i_safety_component: true, annex_i_third_party_assessment: true };
  assert.equal(profileToAnswers(definition, route).annex_i_legislation, undefined);
  const answers = { ...profileToAnswers(definition, route), annex_i_legislation: "none" };
  assert.ok(answersToProfile(definition, answers).missing.includes("annex_i_legislation"));
});

test("numbers use the same grammar as the Python interpreter", () => {
  // The same inputs as NUMBERS_ACCEPTED and NUMBERS_REJECTED in tests/test_intake.py: ASCII
  // digits only, and only ASCII whitespace is trimmed.
  const forms = ["5.", "+5", "-0", "1.e5", "5.5e-3"];
  for (const ok of ["2e25", " 2e25 ", ".5e3", "10", "\t10\n", "\v10\f\r", ...forms, 2e25]) assert.equal(isNumber(ok), true, JSON.stringify(ok));
  const unicode = ["\u0661\u0662", "\uff11\uff12", "\ufeff5", "\u00a05", "5\u2028", "\u30005", "\x1c5", "5\x1f", "5\x85"];
  const edges = ["   ", ".", "e5", "5..", "1e+"];
  for (const bad of ["0x10", "1_000", "1e", "", " ", ...edges, "Infinity", NaN, ...unicode]) assert.equal(isNumber(bad), false, JSON.stringify(bad));
});

test("a long text that is not a number is refused in time that grows with its length", () => {
  // A profile opened from a share link or a file can hold any text. At this length the
  // earlier pattern took seconds on the first two texts and the earlier trim on the third.
  const run = 100_000;
  const digits = "1".repeat(run);
  const texts = [`${digits}x`, `${digits}.${digits}x`, `5${" ".repeat(run)}5`];
  const started = performance.now();
  for (const text of texts) assert.equal(isNumber(text), false);
  assert.ok(performance.now() - started < 2000);
});

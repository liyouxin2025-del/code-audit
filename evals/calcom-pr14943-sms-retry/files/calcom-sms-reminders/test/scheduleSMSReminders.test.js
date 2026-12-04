import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import prisma from "#calcom/prisma";
import { WorkflowActions, WorkflowMethods, WorkflowTemplates } from "#calcom/prisma/enums";
import { twilio } from "#calcom/shims";

import routeHandler from "../packages/features/ee/workflows/api/scheduleSMSReminders.js";

function makeRes() {
  return {
    statusCode: 200,
    body: null,
    status(code) {
      this.statusCode = code;
      return this;
    },
    json(payload) {
      this.body = payload;
      return this;
    },
  };
}

function makeSmsReminder(overrides = {}) {
  const soon = new Date(Date.now() + 2 * 24 * 3600 * 1000).toISOString();
  return {
    id: 1,
    bookingUid: "bk_1",
    method: WorkflowMethods.SMS,
    scheduledDate: soon,
    referenceId: null,
    scheduled: false,
    retryCount: 0,
    workflowStepId: 10,
    workflowStep: {
      action: WorkflowActions.SMS_ATTENDEE,
      sender: "CalTest",
      reminderBody: "Your meeting is coming up",
      template: WorkflowTemplates.CUSTOM,
      workflow: { userId: 1, teamId: null },
    },
    booking: {
      uid: "bk_1",
      startTime: new Date(Date.now() + 3 * 24 * 3600 * 1000),
      endTime: new Date(Date.now() + 3 * 24 * 3600 * 1000 + 1800 * 1000),
      smsReminderNumber: "+15551234567",
      location: "Cal Video",
      description: "",
      metadata: {},
      user: { id: 1, name: "Host", locale: "en", timeZone: "UTC", timeFormat: 12 },
      attendees: [{ name: "Guest", email: "guest@example.com", locale: "en", timeZone: "UTC" }],
      eventType: { title: "Intro Call", bookingFields: null, team: null },
    },
    ...overrides,
  };
}

beforeEach(() => {
  process.env.CRON_API_KEY = "test-cron-secret";
  twilio.__reset();
  prisma.__reset([]);
});

test("rejects unauthenticated requests with 401", async () => {
  const res = makeRes();
  await routeHandler({ method: "POST", headers: { authorization: "wrong" }, query: {} }, res);
  assert.equal(res.statusCode, 401);
});

test("schedules upcoming unscheduled SMS reminders", async () => {
  prisma.__reset([makeSmsReminder({ id: 1 })]);
  const res = makeRes();
  await routeHandler({ method: "POST", headers: { authorization: "test-cron-secret" }, query: {} }, res);
  assert.equal(res.statusCode, 200);
  const [saved] = prisma.__getAll();
  assert.equal(saved.scheduled, true);
  assert.equal(saved.referenceId, "SM_DEFAULT_001");
});

test("increments retryCount when twilio throws", async () => {
  prisma.__reset([makeSmsReminder({ id: 2, retryCount: 0 })]);
  twilio.__setScheduleSMS(async () => {
    throw new Error("Twilio transient error");
  });
  const res = makeRes();
  await routeHandler({ method: "POST", headers: { authorization: "test-cron-secret" }, query: {} }, res);
  assert.equal(res.statusCode, 200);
  const [saved] = prisma.__getAll();
  assert.equal(saved.retryCount, 1);
});

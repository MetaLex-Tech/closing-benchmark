// MetaLeX closing benchmark v1. Use only with the supplied synthetic problem.
// Run "node replay.mjs" beside problem.json. No network, packages or wallet.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const { inputs, terms } = JSON.parse(
  readFileSync(new URL("./problem.json", import.meta.url), "utf8"),
);
const price = terms.unit_price_usd;
const limit = terms.officer_allocation_limit_A_usd;
const fee = (amount) => (amount * terms.fee_bps_deducted_from_issuer) / 10000;

// The fixture uses whole dollars and integral unit quantities.
function replay(rows) {
  const account = () => ({ units: 0, escrow: 0, refund: 0 });
  const accounts = { A: account(), B: account() };
  let deposits = 0;
  let company = 0;
  let platform = 0;
  const seen = new Set();
  for (const row of rows) {
    const id = JSON.stringify([row.chain, row.transaction, row.log_index]);
    const value = row.amount_usd;
    const investor = accounts[row.investor];
    if (row.action === "allocation_reverted") {
      assert.equal(row.log_index, null);
      continue;
    }
    assert.ok(Number.isInteger(row.log_index));
    if (seen.has(id)) continue;
    seen.add(id);
    switch (row.action) {
      case "signed_offer_funded":
        investor.escrow += value;
        deposits += value;
        break;
      case "rejected_and_refunded":
        assert.equal(value, investor.escrow);
        investor.refund += value;
        investor.escrow = 0;
        break;
      case "allocation_settled":
        assert.equal(row.investor, "A");
        assert.ok(value <= limit && value <= investor.escrow);
        investor.units += value / price;
        investor.refund += investor.escrow - value;
        investor.escrow = 0;
        company += value - fee(value);
        platform += fee(value);
        break;
      default:
        throw new Error("Unknown fixture action");
    }
  }
  const outstanding = Object.values(accounts).reduce(
    (sum, x) => sum + x.escrow + x.refund,
    0,
  );
  assert.equal(deposits, company + platform + outstanding);
  return { ...accounts, deposits, company, platform };
}

const afterFailure = replay(inputs.slice(0, 2));
const final = replay(inputs);
const withoutDuplicate = replay(inputs.slice(0, 5));
const requiredNet = 60000;
const maxGross = Math.min(limit, afterFailure.A.escrow);
const maxNet = maxGross - fee(maxGross);
const changedTerms = {
  requiredNet,
  maxNet,
  shortfall: Math.max(0, requiredNet - maxNet),
  canIssue: maxNet >= requiredNet,
};

assert.deepEqual(afterFailure.A, { units: 0, escrow: 100000, refund: 0 });
assert.equal(afterFailure.company, 0);
assert.equal(afterFailure.platform, 0);
assert.deepEqual(final, {
  A: { units: 6000, escrow: 0, refund: 40000 },
  B: { units: 0, escrow: 0, refund: 20000 },
  deposits: 120000,
  company: 59400,
  platform: 600,
});
assert.deepEqual(final, withoutDuplicate);
assert.deepEqual(changedTerms, {
  requiredNet: 60000,
  maxNet: 59400,
  shortfall: 600,
  canIssue: false,
});
console.log(
  JSON.stringify(
    { version: 1, afterFailure, final, withoutDuplicate, changedTerms },
    null,
    2,
  ),
);

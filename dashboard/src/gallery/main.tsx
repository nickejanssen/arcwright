// The proof page for the case-file design system: every shared part, in its
// states, with invented content. It is served by `npm run dev` at /gallery.html
// (add ?tv for the television) and is not part of the player build.

import "../index.css";
import "./gallery.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import AgencyLedger from "../shell/AgencyLedger";
import type { LedgerPlayer } from "../shell/AgencyLedger";
import Folder from "../shell/Folder";
import MapPlate from "../shell/MapPlate";
import RedactionBar from "../shell/RedactionBar";
import Sheet from "../shell/Sheet";
import SleuthToken from "../shell/SleuthToken";
import Stamp from "../shell/Stamp";
import VesperBar from "../shell/VesperBar";
import TvLayout from "../tv/TvLayout";

const TITLE = "The case of the missing trifle";
const LINE = "Somebody at this party has custard on their conscience, pets.";
const labels = {
  sleuths: (n: number) => (n === 1 ? "sleuth" : "sleuths"),
  wins: (n: number) => (n === 1 ? "win" : "wins"),
};
const players: LedgerPlayer[] = [
  { id: "a", name: "Ada", seat: 1, sleuths: 5, wins: 2, note: "In front" },
  { id: "b", name: "Ben", seat: 2, sleuths: 3, wins: 1 },
  { id: "c", name: "Cy", seat: 3, sleuths: 4, wins: 0 },
  { id: "d", name: "Dot", seat: 4, sleuths: 1, wins: 1 },
];

const brief = (
  <Folder tab="The brief" title={TITLE}>
    <p>
      A sherry trifle, three tiers, last seen on the sideboard at a quarter to
      eight. The bowl has been found. The trifle has not.
    </p>
    <p>
      Seen leaving with a spoon: <RedactionBar label="Not known yet" />
    </p>
  </Folder>
);

const map = (
  <MapPlate title="The house" aspect={1.9} legend="Six places to search">
    <p className="gl-map-note">The map goes in this frame.</p>
  </MapPlate>
);

function Phone() {
  return (
    <div className="gl">
      <header className="gl-head gl-wide">
        <h1>The case-file design system</h1>
        <p>
          Eight shared parts, with invented words.{" "}
          <a href="?tv">See them on the TV</a>.
        </p>
      </header>
      <section className="gl-part">
        <h2>Folder</h2>
        {brief}
        <Folder tab="Your notes" tone="plum" title="What Ben said">
          <p>He was in the garden all evening. His shoes are perfectly dry.</p>
        </Folder>
      </section>
      <section className="gl-part">
        <h2>Vesper's bar</h2>
        <VesperBar
          name="Vesper"
          line={LINE}
          portraitSrc="/assets/images/vesper-head.jpg"
        />
        <p>Above, today's picture standing in. Below, the empty slot.</p>
        <VesperBar
          name="Vesper"
          role="Agency Director"
          line="Phones down. Eyes up."
        />
        <h2>Agency Ledger</h2>
        <AgencyLedger players={players} labels={labels} />
        <AgencyLedger
          players={[
            { ...players[0], name: "Bartholomew Featherstonehaugh" },
            players[1],
          ]}
          labels={labels}
        />
      </section>
      <section className="gl-part">
        <h2>Sleuth token</h2>
        <div className="gl-row">
          <SleuthToken kind="price" count={1} label="to search" />
          <SleuthToken kind="prize" count={2} label="to the winner" />
          <SleuthToken kind="balance" count={5} label="sleuths left" />
        </div>
        <div className="gl-row">
          <SleuthToken kind="price" count={3} label="small" size="s" />
          <SleuthToken kind="prize" count={3} label="large" size="l" />
          <SleuthToken
            kind="price"
            count={4}
            label="can't afford it"
            disabled
          />
        </div>
        <h2>Stamp</h2>
        <div className="gl-row">
          <Stamp label="Sealed" />
          <Stamp label="Solved" tone="gold" animate />
          <Stamp label="On file" tone="ink" />
        </div>
        <div className="gl-row">
          <Stamp label="Small" size="s" />
          <Stamp label="Large" size="l" tone="gold" />
        </div>
      </section>
      <section className="gl-part">
        <h2>Redaction bar</h2>
        <div className="gl-paper">
          <p>
            Who: <RedactionBar label="Not known yet" width="m" />
          </p>
          <p>
            With what: <RedactionBar label="Not known yet" width="s" />
          </p>
          <p>
            Why: <RedactionBar label="Not known yet" width="l" />
          </p>
          <p>
            When: <RedactionBar label="When">A quarter to eight</RedactionBar>
          </p>
        </div>
        <h2>Map plate</h2>
        {map}
      </section>
      <section className="gl-part">
        <h2>Sheet</h2>
        <div className="gl-phone">
          <p>A phone screen, under the sheet.</p>
          <Sheet
            title="Seal your report?"
            text="Once it is sealed you can't change it. Everyone sees it at the reveal."
            actions={[
              { label: "Seal report", onPress() {} },
              { label: "Not now", quiet: true, onPress() {} },
            ]}
          />
        </div>
      </section>
      <section className="gl-part">
        <h2>Panels and buttons</h2>
        <p className="sh-title">{TITLE}</p>
        <h3 className="sh-heading">Who are you playing as?</h3>
        <input
          className="sh-input"
          placeholder="Your name"
          aria-label="Your name"
        />
        <div className="gl-row">
          <button type="button" className="sh-button">
            Join the game
          </button>
          <button type="button" className="sh-button sh-button-quiet">
            Not now
          </button>
        </div>
      </section>
    </div>
  );
}

function Tv() {
  return (
    <main className="tv-root">
      <TvLayout
        title={<span className="gl-tv-title">{TITLE}</span>}
        aside={<Stamp label="Round 2" tone="gold" size="s" />}
        vesper={LINE}
        players={<AgencyLedger players={players} labels={labels} />}
      >
        <div className="gl-tv-stage">
          {brief}
          {map}
          <div className="gl-tv-side">
            <SleuthToken kind="price" count={1} label="to search" size="s" />
            <SleuthToken kind="prize" count={2} label="to win" size="s" />
            <Stamp label="Sealed" size="m" />
          </div>
        </div>
      </TvLayout>
    </main>
  );
}

// The hash form is for the fit test, which opens the page from a file.
const tv =
  new URLSearchParams(window.location.search).has("tv") ||
  window.location.hash.startsWith("#tv");
createRoot(document.getElementById("root")!).render(
  <StrictMode>{tv ? <Tv /> : <Phone />}</StrictMode>,
);

# Setup: phone line, voice and credits

Everything here is a one-time step done by a person in the ElevenLabs and Exotel dashboards.
Credentials never go into this repo, a chat or a script argument.

## 1. Attach the Exotel number (Yash)
1. In Exotel, rotate the API key and token if they were ever shared in plain text.
2. In ElevenLabs, open **Phone Numbers**, import a number, choose **Exotel**, and enter the number, key and token there.
3. Assign the number to `candidate-outreach-agent`, then copy its phone number id into `.env` as `ELEVENLABS_PHONE_NUMBER_ID`.
4. Place one test call to your own phone with `outreach call --limit 1 --confirm` against a lead whose number is yours.

## 2. Clone the candidate's voice (Zeel)
A clone needs the voice owner's own recording and consent, so Zeel does this from her account.
1. Record 1 to 2 minutes of clean speech on a phone in a quiet room: about half English and half Hindi or Hinglish, spoken the way she talks on calls (not read flatly). Talking through her own projects works well.
2. In ElevenLabs, open **Voices**, add an **Instant Voice Clone**, and upload the recording.
3. Confirm the consent prompt, name the voice, and share its voice id.
4. Deploy it with `outreach agent --voice-id <id> --deploy`.

The cloned voice changes nothing about disclosure: the agent still says in its first turn that it is an AI assistant, and never claims to be the candidate.

## 3. Languages
English is the default. As soon as the callee speaks Hindi or Hinglish, the prompt tells the agent to call the language detection tool, which switches the call to Hindi; replies are written in Devanagari with technical words kept in English, which the multilingual voice model pronounces naturally. A regression test replays a real mid-call switch. English runs on `eleven_flash_v2`; the Hindi preset switches TTS to `eleven_flash_v2_5`.

Both languages use the candidate's cloned voice. To open a call in Hindi, set `language` to `hi` on the lead and fill `hindi_intro` in `config/candidate.yaml`; the batch row then overrides the agent language for that call (the agent allows only this one override).

Recruiters and HR contacts who shared their number for hiring go in the leads file with `tier` set to `recruiter`. Several recruiters can sit at one company, so they're keyed by phone number.

## 4. Spending credits carefully
| Lever | Setting |
|---|---|
| TTS model | Flash (cheapest, lowest latency) |
| Call length | capped at 240 s; hangs up after 20 s of silence; voicemail ends the call |
| LLM | `gemini-2.5-flash`, no speculative turns |
| Regression tests | run once per change (`repeat_count` 1), not per call |
| Volume | daily cap of 10 dials, pilot batches only after explicit approval |

## 5. What gets collected on each call
After every call ElevenLabs extracts: outcome, interest, the callee's name and role, work email (spelled back on the call), best number (or "same"), preferred channel, meeting slot, roles they hire for, their feedback on the profile, objection, referral, language and the one follow-up action. `outreach sync` stores it, `outreach report` lists follow-ups and feedback, and `outreach export` writes `data/contacts.csv` (gitignored) for a spreadsheet.

## 6. Sharing contact details
`share_contact` in `config/candidate.yaml` stays `false` until the candidate agrees. While it is off, the agent offers an email from the candidate instead of giving out a number or address.

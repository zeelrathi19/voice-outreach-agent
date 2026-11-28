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
1. In ElevenLabs, open **Voices**, add an **Instant Voice Clone**, and upload 1 to 2 minutes of clean speech: about half English and half Hindi or Hinglish, read naturally.
2. Confirm the consent prompt, name the voice, and share its voice id.
3. Deploy it with `outreach agent --voice-id <id> --deploy`.

The cloned voice changes nothing about disclosure: the agent still says in its first turn that it is an AI assistant, and never claims to be the candidate.

## 3. Languages
English is the default. The language detection tool switches to Hindi when the callee speaks it, and the prompt mirrors Hinglish while keeping technical words in English. English runs on `eleven_flash_v2`; the Hindi preset switches TTS to `eleven_flash_v2_5`.

## 4. Spending credits carefully
| Lever | Setting |
|---|---|
| TTS model | Flash (cheapest, lowest latency) |
| Call length | capped at 240 s; hangs up after 20 s of silence; voicemail ends the call |
| LLM | `gemini-2.5-flash`, no speculative turns |
| Regression tests | run once per change (`repeat_count` 1), not per call |
| Volume | daily cap of 10 dials, pilot batches only after explicit approval |

## 5. Sharing contact details
`share_contact` in `config/candidate.yaml` stays `false` until the candidate agrees. While it is off, the agent offers an email from the candidate instead of giving out a number or address.

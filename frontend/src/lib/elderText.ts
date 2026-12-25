/** Text for the public elder page. The page follows the language chosen for the link. */
const en = {
  loading: 'Loading your message...',
  from: (name: string) => `A message from ${name}`,
  greeting: (name: string) => `Namaste, ${name}`,
  listen: 'Listen to this message',
  stop: 'Stop listening',
  playing: 'Playing the message.',
  deviceVoice: 'Reading aloud using your device voice.',
  noVoice: 'Voice playback is not supported on this device.',
  replyTitle: 'Tap to send a reply',
  doingWell: 'I am doing well',
  callMe: 'Please call me',
  thinking: 'Thinking of you too',
  writeLabel: 'Or write a short note',
  writeHint: 'Write here...',
  send: 'Send my note',
  sent: 'Your message has been sent warmly to your family!',
  failed: 'Your reply could not be sent. Please try again, or call your family.',
  footer: (name: string) => `This private link expires automatically and only shows this message from ${name}.`,
};

export type ElderText = typeof en;

const hi: ElderText = {
  loading: 'आपका संदेश खुल रहा है...',
  from: (name) => `${name} का संदेश`,
  greeting: (name) => `नमस्ते, ${name}`,
  listen: 'संदेश सुनें',
  stop: 'रोकें',
  playing: 'संदेश सुनाया जा रहा है।',
  deviceVoice: 'आपके फ़ोन की आवाज़ में पढ़ा जा रहा है।',
  noVoice: 'इस फ़ोन पर आवाज़ नहीं चल सकती।',
  replyTitle: 'जवाब देने के लिए दबाएँ',
  doingWell: 'मैं ठीक हूँ',
  callMe: 'मुझे फ़ोन करो',
  thinking: 'मुझे भी तुम्हारी याद आती है',
  writeLabel: 'या छोटा सा संदेश लिखें',
  writeHint: 'यहाँ लिखें...',
  send: 'संदेश भेजें',
  sent: 'आपका संदेश परिवार तक पहुँच गया!',
  failed: 'जवाब नहीं जा सका। फिर से कोशिश करें या परिवार को फ़ोन करें।',
  footer: (name) => `यह निजी लिंक अपने आप बंद हो जाएगा। इसमें केवल ${name} का यह संदेश दिखता है।`,
};

const mr: ElderText = {
  loading: 'तुमचा संदेश उघडत आहे...',
  from: (name) => `${name} यांचा संदेश`,
  greeting: (name) => `नमस्कार, ${name}`,
  listen: 'संदेश ऐका',
  stop: 'थांबवा',
  playing: 'संदेश वाजत आहे.',
  deviceVoice: 'तुमच्या फोनच्या आवाजात वाचत आहे.',
  noVoice: 'या फोनवर आवाज चालू शकत नाही.',
  replyTitle: 'उत्तर देण्यासाठी दाबा',
  doingWell: 'माझी तब्येत ठीक आहे',
  callMe: 'मला फोन कर',
  thinking: 'मलाही तुझी आठवण येते',
  writeLabel: 'किंवा छोटा संदेश लिहा',
  writeHint: 'इथे लिहा...',
  send: 'संदेश पाठवा',
  sent: 'तुमचा संदेश कुटुंबापर्यंत पोहोचला!',
  failed: 'उत्तर पाठवता आले नाही. पुन्हा प्रयत्न करा किंवा घरच्यांना फोन करा.',
  footer: (name) => `ही खासगी लिंक आपोआप बंद होईल. यात फक्त ${name} यांचा हा संदेश दिसतो.`,
};

export function elderText(languageCode: string | undefined): ElderText {
  if (languageCode?.startsWith('hi')) return hi;
  if (languageCode?.startsWith('mr')) return mr;
  return en;
}

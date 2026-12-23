// Scene order follows the project road map (stages 01–15).
import * as S from "./scenes.js";
import * as J from "./journey.js";

const with_ = (scene, props) => Object.assign(scene, props);

export const SCENES = [
  S.opening,
  with_(S.everyday, { kicker: "Problem" }),
  J.goals,
  J.roadmap,
  J.inspect,                                                     // 01
  J.split,                                                       // 02
  with_(S.concept, { kicker: "Temsil · aşama 03'ten itibaren", stages: [3],
    line: "TF-IDF, bir metinde sık geçen ama diğer metinlerde az rastlanan ifadelere daha yüksek ağırlık verebilir. Turuncu çizgiler ortak ifadeleri gösteriyor." }),
  J.baseline,                                                    // 03
  J.tuneSmall,                                                   // 04–05
  J.scale,                                                       // 06
  J.protocol,                                                    // 07–08
  J.memory,                                                      // 09
  with_(S.interactive, { kicker: "Aşama 09–10 · Sekiz deney", stages: [9, 10] }),
  S.growth,
  J.models,                                                      // 11–12
  with_(S.architecture, { kicker: "Seçilen model", stages: [12] }),
  with_(S.errors, { kicker: "Aşama 13 · Hata analizi", stages: [13] }),
  S.results,
  J.demo,                                                        // 15
  S.caveats,
  S.next,
  J.closing,
];

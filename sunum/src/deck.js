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
    line: "Modelin girdisi kelime ağırlıkları. Nadir kelimeler daha çok ağırlık taşır; ortak kelimeler ilk ipucudur." }),
  J.baseline,                                                    // 03
  J.tuneSmall,                                                   // 04–05
  J.scale,                                                       // 06
  J.protocol,                                                    // 07–08
  J.memory,                                                      // 09
  with_(S.interactive, { kicker: "Aşama 09–10 · Sekiz deney", stages: [9, 10] }),
  J.models,                                                      // 11–12
  with_(S.architecture, { kicker: "Seçilen model", stages: [12] }),
  with_(S.errors, { kicker: "Aşama 13 · Hata analizi", stages: [13] }),
  with_(S.results, { kicker: "Aşama 14 · Resmî test", stages: [14], title: "Test seti bir kez açıldı",
    line: "Önce doğrulama tahminlerini arşivle 0 farkla yeniden ürettik; sonra 425.762 test eşleşmesinde tek bir değerlendirme yaptık." }),
  J.demo,                                                        // 15
  S.caveats,
  S.next,
  J.closing,
];

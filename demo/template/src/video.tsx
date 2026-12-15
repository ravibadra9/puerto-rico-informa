import React from 'react';
import {AbsoluteFill, Audio, Composition, Img, OffthreadVideo, Sequence, interpolate, registerRoot, staticFile, useCurrentFrame} from 'remotion';
import {loadFont as loadAnton} from '@remotion/google-fonts/Anton';
import {loadFont as loadInter} from '@remotion/google-fonts/Inter';
import timeline from './timeline.json';
import brand from './brand.json';

const {fontFamily: ANTON} = loadAnton('normal', {weights: ['400'], subsets: ['latin']});
const {fontFamily: INTER} = loadInter('normal', {weights: ['500', '700', '800'], subsets: ['latin']});
const {red: RED, blue: BLUE, dark: DARK, accent: YELLOW} = brand.colors;

type StoryId = 'bayamon' | 'dorado' | 'carolina';
const stories: Record<StoryId, {n: string; tag: string; headline: string; short: string; bg: string; rows: [string, string][]}> = {
  bayamon: {
    n: '01 / 03', tag: 'BAYAMÓN · LUNES 14 DE DICIEMBRE', headline: "DOBLE ASESINATO FRENTE A UN CHURCH'S", short: 'BAYAMÓN · Doble asesinato', bg: 'bay-c.jpg',
    rows: [['VÍCTIMA 1', 'Eric García Sanabria, 47 años'], ['VÍCTIMA 2', 'Jean Michael Morales Rivera, 33 años'], ['VEHÍCULO', 'Toyota Tundra gris'], ['SOSPECHOSOS', '4 personas, Mitsubishi G4 oscuro'], ['POSIBLE MÓVIL', 'Acecho / narcotráfico (bajo investigación)'], ['ESTADO', 'Huyeron a pie. Los están buscando']],
  },
  dorado: {
    n: '02 / 03', tag: 'DORADO · LUNES 14 DE DICIEMBRE', headline: 'NIÑO DE 9 AÑOS AMARRADO A UN ÁRBOL', short: 'DORADO · Presunto maltrato', bg: 'dor-a.jpg',
    rows: [['LUGAR', 'Sector San Antonio, barrio Higuillar'], ['AVISO', 'Llamada anónima a la Policía'], ['MENOR', 'Niño, 9 años según la Policía'], ['DETENIDA', 'La madre, 26 años'], ['SU VERSIÓN', 'Dijo que lo amarró como castigo'], ['ESTADO', 'Arrestada. Se presume inocente']],
  },
  carolina: {
    n: '03 / 03', tag: 'CAROLINA · PLAZA CAROLINA', headline: 'GOLPEAN A UN SEÑOR DE 67 AÑOS CON BASTÓN', short: 'CAROLINA · Agresión a adulto mayor', bg: 'car-a.jpg',
    rows: [['PERJUDICADO', 'Hombre de 67 años, usa bastón'], ['LUGAR', 'Estacionamiento de Plaza Carolina'], ['ORIGEN', 'Discusión mientras se estacionaba'], ['HERIDAS', 'Golpes en el rostro y la cabeza'], ['SALUD', 'Estable'], ['ESTADO', 'Sospechoso identificado y citado']],
  },
};

const TopBar: React.FC<{n?: string}> = ({n}) => (
  <>
    <div style={{position: 'absolute', top: 36, left: 48, display: 'flex', fontFamily: ANTON, fontSize: 40, letterSpacing: 2}}>
      {brand.logo ? <Img src={staticFile(brand.logo)} style={{height: 72}} /> : <div style={{background: RED, color: '#fff', padding: '8px 22px'}}>{brand.name}</div>}
      <div style={{background: '#fff', color: BLUE, padding: '8px 22px'}}>{brand.date}</div>
    </div>
    {n ? <div style={{position: 'absolute', top: 36, right: 48, background: YELLOW, color: DARK, fontFamily: ANTON, fontSize: 40, padding: '8px 22px'}}>{n}</div> : null}
  </>
);

const Ticker: React.FC = () => (
  <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 58, background: BLUE, color: '#fff', display: 'flex', alignItems: 'center', fontFamily: INTER, fontWeight: 700, fontSize: 27, borderTop: `5px solid ${RED}`}}>
    <div style={{background: YELLOW, color: DARK, height: '100%', display: 'flex', alignItems: 'center', padding: '0 28px', fontWeight: 800}}>HOY</div>
    <div style={{paddingLeft: 28}}>{brand.ticker}</div>
  </div>
);

const LowerThird: React.FC<{id: StoryId}> = ({id}) => {
  const f = useCurrentFrame();
  const s = stories[id];
  const big = f < 240;
  const x = interpolate(big ? f : f - 240, [0, 12], [-1920, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (!big) {
    return <div style={{position: 'absolute', left: 48, bottom: 84, transform: `translateX(${x}px)`, background: DARK, borderLeft: `10px solid ${RED}`, color: '#fff', fontFamily: INTER, fontWeight: 700, fontSize: 32, padding: '12px 26px'}}>{s.short}</div>;
  }
  return (
    <div style={{position: 'absolute', left: 0, width: 1920, bottom: 58, height: 262, transform: `translateX(${x}px)`, background: `linear-gradient(90deg, ${DARK}, ${BLUE})`, borderTop: `8px solid ${RED}`, padding: '24px 56px', boxSizing: 'border-box'}}>
      <div style={{display: 'inline-block', background: YELLOW, color: DARK, fontFamily: INTER, fontWeight: 800, fontSize: 28, padding: '6px 18px', letterSpacing: 2}}>{s.tag}</div>
      <div style={{fontFamily: ANTON, color: '#fff', fontSize: 80, lineHeight: 1.1, marginTop: 14, whiteSpace: 'nowrap'}}>{s.headline}</div>
    </div>
  );
};

const Bg: React.FC<{src: string}> = ({src}) => (
  <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(.25) blur(20px)', transform: 'scale(1.15)'}} />
);

const Intro: React.FC = () => {
  const f = useCurrentFrame();
  const items = [['01', 'BAYAMÓN', 'Fueron por pollo y los esperaban'], ['02', 'DORADO', 'Niño de 9 años amarrado a un árbol'], ['03', 'CAROLINA', 'Le cayó a golpes a un señor con bastón']];
  return (
    <AbsoluteFill style={{background: DARK}}>
      <Bg src="bay-c.jpg" />
      <TopBar />
      <div style={{position: 'absolute', left: 110, top: 190, color: '#fff', fontFamily: ANTON}}>
        <div style={{fontSize: 56, color: YELLOW, letterSpacing: 6}}>LA RUTA DE HOY</div>
        <div style={{fontSize: 190, lineHeight: 1.04}}>3 NOTICIAS</div>
      </div>
      {items.map(([n, t, s], i) => (
        <div key={n} style={{position: 'absolute', left: 110, top: 565 + i * 128, display: 'flex', alignItems: 'center', height: 106, width: 1450, background: 'rgba(7,17,43,.88)', borderLeft: `14px solid ${RED}`, transform: `translateX(${interpolate(f, [20 + i * 25, 36 + i * 25], [-1700, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}px)`}}>
          <div style={{fontFamily: ANTON, fontSize: 68, color: YELLOW, width: 150, textAlign: 'center'}}>{n}</div>
          <div style={{fontFamily: ANTON, fontSize: 56, color: '#fff', width: 330}}>{t}</div>
          <div style={{fontFamily: INTER, fontWeight: 500, fontSize: 38, color: '#C9D4EE'}}>{s}</div>
        </div>
      ))}
    </AbsoluteFill>
  );
};

const Values: React.FC<{id: StoryId}> = ({id}) => {
  const f = useCurrentFrame();
  const s = stories[id];
  return (
    <AbsoluteFill style={{background: DARK}}>
      <Bg src={s.bg} />
      <TopBar n={s.n} />
      <div style={{position: 'absolute', left: 70, top: 165, width: 650, height: 790, overflow: 'hidden', border: '6px solid #fff', boxSizing: 'border-box'}}>
        <Img src={staticFile(s.bg)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1 + f * 0.0003})`}} />
      </div>
      <div style={{position: 'absolute', left: 770, right: 70, top: 165}}>
        <div style={{fontFamily: ANTON, fontSize: 70, color: '#fff', marginBottom: 20}}>LO QUE SE SABE</div>
        {s.rows.map(([k, v], i) => {
          const at = 12 + i * 45;
          return (
            <div key={k} style={{height: 108, marginBottom: 11, background: 'rgba(7,17,43,.9)', borderLeft: `10px solid ${i === 5 ? YELLOW : RED}`, padding: '12px 26px', boxSizing: 'border-box', opacity: interpolate(f, [at, at + 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), transform: `translateX(${interpolate(f, [at, at + 12], [120, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}px)`}}>
              <div style={{fontFamily: INTER, fontWeight: 800, fontSize: 23, letterSpacing: 3, color: YELLOW}}>{k}</div>
              <div style={{fontFamily: INTER, fontWeight: 700, fontSize: 38, color: '#fff', marginTop: 4, whiteSpace: 'nowrap'}}>{v}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Outro: React.FC = () => (
  <AbsoluteFill style={{background: DARK}}>
    <Bg src="dor-a.jpg" />
    <TopBar />
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', textAlign: 'center'}}>
      <div style={{fontFamily: ANTON, fontSize: 64, color: YELLOW, letterSpacing: 6}}>HASTA AQUÍ EL VIAJE DE HOY</div>
      <div style={{fontFamily: ANTON, fontSize: 138, color: '#fff', lineHeight: 1.15, marginTop: 20}}>¿DE QUÉ PUEBLO<br />TE MONTASTE?</div>
      <div style={{display: 'flex', gap: 28, marginTop: 58, fontFamily: ANTON, fontSize: 52}}>
        <div style={{background: RED, color: '#fff', padding: '16px 40px'}}>SUSCRÍBETE</div>
        <div style={{background: '#fff', color: BLUE, padding: '16px 40px'}}>DALE LIKE</div>
        <div style={{background: YELLOW, color: DARK, padding: '16px 40px'}}>COMENTA</div>
      </div>
    </AbsoluteFill>
  </AbsoluteFill>
);

const Clip: React.FC<{file: string; frames: number}> = ({file, frames}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <OffthreadVideo muted src={staticFile(file)} style={{width: '100%', height: '100%', transform: `scale(${1 + 0.05 * (f / frames)})`}} />
    </AbsoluteFill>
  );
};

type Shot = {type: string; frames: number; file?: string; kind?: string};
const Main: React.FC = () => {
  let sectionStart = 0;
  return (
    <AbsoluteFill style={{background: DARK}}>
      <Audio src={staticFile('music.mp3')} loop volume={0.06} />
      {timeline.map((sec) => {
        const from = sectionStart;
        sectionStart += sec.frames;
        let t = 0;
        return (
          <Sequence key={sec.name} from={from} durationInFrames={sec.frames} name={sec.name}>
            <Audio src={staticFile(`${sec.name}.mp3`)} />
            {(sec.shots as Shot[]).map((sh, i) => {
              const at = t;
              t += sh.frames;
              let body: React.ReactNode;
              if (sh.type === 'clip') {
                body = (
                  <>
                    <Clip file={sh.file!} frames={sh.frames} />
                    <TopBar n={sec.story ? stories[sec.story as StoryId].n : undefined} />
                  </>
                );
              } else if (sh.kind === 'intro') body = <Intro />;
              else if (sh.kind === 'outro') body = <Outro />;
              else body = <Values id={sh.kind as StoryId} />;
              return <Sequence key={i} from={at} durationInFrames={sh.frames}>{body}</Sequence>;
            })}
            {sec.story ? (
              (() => {
                let c = 0;
                return (sec.shots as Shot[]).map((sh, i) => {
                  const at = c;
                  c += sh.frames;
                  return sh.type === 'clip' ? (
                    <Sequence key={`lt${i}`} from={at} durationInFrames={sh.frames}>
                      <Sequence from={-at}><LowerThird id={sec.story as StoryId} /></Sequence>
                    </Sequence>
                  ) : null;
                });
              })()
            ) : null}
          </Sequence>
        );
      })}
      <Ticker />
    </AbsoluteFill>
  );
};

const total = timeline.reduce((a, s) => a + s.frames, 0);
registerRoot(() => <Composition id="Demo" component={Main} width={1920} height={1080} fps={30} durationInFrames={total} />);

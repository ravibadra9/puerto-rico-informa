import React from 'react';
import {AbsoluteFill, Img, Still, registerRoot, staticFile} from 'remotion';
import {loadFont as loadAnton} from '@remotion/google-fonts/Anton';
import {loadFont as loadInter} from '@remotion/google-fonts/Inter';

const {fontFamily: ANTON} = loadAnton('normal', {weights: ['400'], subsets: ['latin']});
const {fontFamily: INTER} = loadInter('normal', {weights: ['500', '700', '800'], subsets: ['latin']});

const RED = '#E4002B';
const BLUE = '#0A2A66';
const DARK = '#07112B';
const YELLOW = '#FFD400';
const BRAND = 'LA RUTA PR';

const TopBar: React.FC<{n?: string}> = ({n}) => (
  <>
    <div style={{position: 'absolute', top: 36, left: 48, display: 'flex', fontFamily: ANTON, fontSize: 40, letterSpacing: 2}}>
      <div style={{background: RED, color: '#fff', padding: '8px 22px'}}>{BRAND}</div>
      <div style={{background: '#fff', color: BLUE, padding: '8px 22px'}}>MIÉ 16 DIC</div>
    </div>
    {n ? (
      <div style={{position: 'absolute', top: 36, right: 48, background: YELLOW, color: DARK, fontFamily: ANTON, fontSize: 40, padding: '8px 22px'}}>{n}</div>
    ) : null}
  </>
);

const Ticker: React.FC<{text: string}> = ({text}) => (
  <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 58, background: BLUE, color: '#fff', display: 'flex', alignItems: 'center', fontFamily: INTER, fontWeight: 700, fontSize: 27, borderTop: `5px solid ${RED}`}}>
    <div style={{background: YELLOW, color: DARK, height: '100%', display: 'flex', alignItems: 'center', padding: '0 28px', fontWeight: 800}}>HOY</div>
    <div style={{paddingLeft: 28}}>{text}</div>
  </div>
);

const TICK = 'BAYAMÓN: doble asesinato   •   DORADO: menor hallado amarrado   •   CAROLINA: agresión a adulto mayor';

const Intro = () => (
  <AbsoluteFill style={{background: DARK}}>
    <Img src={staticFile('bay-c.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(.28) blur(20px)', transform: 'scale(1.15)'}} />
    <TopBar />
    <div style={{position: 'absolute', left: 110, top: 190, color: '#fff', fontFamily: ANTON}}>
      <div style={{fontSize: 56, color: YELLOW, letterSpacing: 6}}>LA RUTA DE HOY</div>
      <div style={{fontSize: 190, lineHeight: 1.04}}>3 NOTICIAS</div>
    </div>
    {[['01', 'BAYAMÓN', 'Fueron por pollo y los esperaban'], ['02', 'DORADO', 'Niño de 9 años amarrado a un árbol'], ['03', 'CAROLINA', 'Le cayó a golpes a un señor con bastón']].map(([n, t, s], i) => (
      <div key={n} style={{position: 'absolute', left: 110, top: 565 + i * 128, display: 'flex', alignItems: 'center', height: 106, width: 1450, background: 'rgba(7,17,43,.88)', borderLeft: `14px solid ${RED}`}}>
        <div style={{fontFamily: ANTON, fontSize: 68, color: YELLOW, width: 150, textAlign: 'center'}}>{n}</div>
        <div style={{fontFamily: ANTON, fontSize: 56, color: '#fff', width: 330}}>{t}</div>
        <div style={{fontFamily: INTER, fontWeight: 500, fontSize: 38, color: '#C9D4EE'}}>{s}</div>
      </div>
    ))}
    <Ticker text={TICK} />
  </AbsoluteFill>
);

const Footage = () => (
  <AbsoluteFill style={{background: DARK}}>
    <Img src={staticFile('bay-b.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    <TopBar n="01 / 03" />
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 58, height: 262, background: `linear-gradient(90deg, ${DARK}, ${BLUE})`, borderTop: `8px solid ${RED}`, padding: '24px 56px', boxSizing: 'border-box'}}>
      <div style={{display: 'inline-block', background: YELLOW, color: DARK, fontFamily: INTER, fontWeight: 800, fontSize: 28, padding: '6px 18px', letterSpacing: 2}}>BAYAMÓN · LUNES 14 DE DICIEMBRE</div>
      <div style={{fontFamily: ANTON, color: '#fff', fontSize: 84, lineHeight: 1.1, marginTop: 14}}>DOBLE ASESINATO FRENTE A UN CHURCH'S</div>
    </div>
    <Ticker text={TICK} />
  </AbsoluteFill>
);

const Values = () => {
  const rows = [
    ['VÍCTIMA 1', 'Eric García Sanabria, 47 años'],
    ['VÍCTIMA 2', 'Jean Michael Morales Rivera, 33 años'],
    ['VEHÍCULO', 'Toyota Tundra gris'],
    ['SOSPECHOSOS', '4 personas, Mitsubishi G4 oscuro'],
    ['POSIBLE MÓVIL', 'Acecho / narcotráfico (bajo investigación)'],
    ['ESTADO', 'Huyeron a pie. Los están buscando'],
  ];
  return (
    <AbsoluteFill style={{background: DARK}}>
      <Img src={staticFile('bay-a.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(.25) blur(20px)', transform: 'scale(1.15)'}} />
      <TopBar n="01 / 03" />
      <div style={{position: 'absolute', left: 70, top: 165, width: 650, height: 790, overflow: 'hidden', border: '6px solid #fff', boxSizing: 'border-box'}}>
        <Img src={staticFile('bay-c.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 50%'}} />
      </div>
      <div style={{position: 'absolute', left: 770, right: 70, top: 165}}>
        <div style={{fontFamily: ANTON, fontSize: 70, color: '#fff', marginBottom: 20}}>LO QUE SE SABE</div>
        {rows.map(([k, v], i) => (
          <div key={k} style={{height: 108, marginBottom: 11, background: 'rgba(7,17,43,.9)', borderLeft: `10px solid ${i === 5 ? YELLOW : RED}`, padding: '12px 26px', boxSizing: 'border-box'}}>
            <div style={{fontFamily: INTER, fontWeight: 800, fontSize: 23, letterSpacing: 3, color: YELLOW}}>{k}</div>
            <div style={{fontFamily: INTER, fontWeight: 700, fontSize: 38, color: '#fff', marginTop: 4, whiteSpace: 'nowrap'}}>{v}</div>
          </div>
        ))}
      </div>
      <Ticker text="Fuente: Policía de Puerto Rico" />
    </AbsoluteFill>
  );
};

const Outro = () => (
  <AbsoluteFill style={{background: DARK}}>
    <Img src={staticFile('dor-a.jpg')} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(.22) blur(20px)', transform: 'scale(1.15)'}} />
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
    <Ticker text="Noticias de Puerto Rico, todos los días" />
  </AbsoluteFill>
);

const list = {intro: Intro, footage: Footage, values: Values, outro: Outro};
registerRoot(() => (
  <>
    {Object.entries(list).map(([id, C]) => (
      <Still key={id} id={id} component={C} width={1920} height={1080} />
    ))}
  </>
));

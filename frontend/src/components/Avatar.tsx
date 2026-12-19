import type { AvatarConfig } from '../api/types';
export const defaultAvatar: AvatarConfig = { face: 'round', skin: '#d99b72', hair: 'short', hairColor: '#49332d', outfit: 'tee', outfitColor: '#17644d', accessory: 'none', expression: 'smile' };
const skins = ['#f5d5b7','#e9b991','#d99b72','#b97750','#8c563c','#603b32'];
export function Avatar({ config, size = 96, state = 'normal' }: { config?: Partial<AvatarConfig> | null; size?: number; state?: 'normal' | 'dashed' | 'greyed' | 'empty' }) {
 const c = { ...defaultAvatar, ...config }; const skin = skins.includes(c.skin) ? c.skin : c.skin;
 return <svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label={state==='empty'?'Empty seat':'Festive avatar'} className={`avatar ${state}`}>
  <circle cx="50" cy="50" r="47" fill="#fff7e9" stroke={state === 'dashed' ? '#b83d4c' : '#e7c98a'} strokeWidth="3" strokeDasharray={state === 'dashed' ? '6 5' : undefined}/>
  {state === 'empty' && <path d="M50 31v38M31 50h38" stroke="#17644d" strokeWidth="6" strokeLinecap="round"/>}
  {state !== 'empty' && <>
  <path d="M17 91 Q20 66 50 66 Q80 66 83 91Z" fill={c.outfitColor}/><ellipse cx="50" cy="48" rx="26" ry="30" fill={skin}/>
  {c.hair !== 'bald' && <path d="M24 46 Q18 14 50 17 Q81 17 76 47 Q66 32 56 31 Q42 41 24 37Z" fill={c.hairColor}/>}
  {c.accessory === 'santa hat' && <><path d="M26 28 Q40 0 72 23 L76 32Z" fill="#b83d4c"/><circle cx="75" cy="26" r="6" fill="white"/></>}
  {c.accessory === 'glasses' && <><circle cx="40" cy="48" r="8" fill="none" stroke="#43352c" strokeWidth="2"/><circle cx="60" cy="48" r="8" fill="none" stroke="#43352c" strokeWidth="2"/><path d="M48 48h4" stroke="#43352c" strokeWidth="2"/></>}
  {c.accessory !== 'glasses' && <><circle cx="40" cy="48" r="2" fill="#332720"/><circle cx="60" cy="48" r="2" fill="#332720"/></>}
  {c.expression === 'smile' ? <path d="M41 60 Q50 69 59 60" fill="none" stroke="#823f3b" strokeWidth="2.5" strokeLinecap="round"/> : c.expression === 'laugh' ? <path d="M41 58 Q50 72 59 58Z" fill="#823f3b"/> : <path d="M43 62h14" stroke="#823f3b" strokeWidth="2.5" strokeLinecap="round"/>}
  {c.accessory === 'scarf' && <path d="M28 75 Q50 84 72 75 L70 84 Q50 92 30 83Z" fill="#d6a741"/>}
  </>}
 </svg>;
}

import type { ReactNode } from 'react';

export type SeatPosition = { x: number; y: number; label?: string };
type Props = { seats?: SeatPosition[]; compact?: boolean };
const defaultSeats: SeatPosition[] = [{x:34,y:145},{x:75,y:186},{x:145,y:196},{x:215,y:186},{x:256,y:145},{x:145,y:224}];
function Room({ seats = defaultSeats, compact = false, children }: Props & { children: ReactNode }) {
 return <svg className="room-art" viewBox="0 0 290 245" role="img" aria-label="Illustrated Secret Santa room" style={{width:compact?'100%':undefined}}>
  <ellipse cx="145" cy="210" rx="118" ry="24" fill="#ead9bd"/><path d="M34 42 Q34 25 52 25H238Q256 25 256 42V154H34Z" fill="#f7e9d1" stroke="#d8c5a6" strokeWidth="3"/>
  <path d="M54 48H236V135H54Z" fill="#e8f0df"/><circle cx="144" cy="87" r="30" fill="#fff8ea" stroke="#d6a741" strokeWidth="3"/><path d="M144 58l8 20 21-2-16 13 6 20-19-12-18 12 6-20-16-13 21 2Z" fill="#b83d4c"/>
  {children}
  {seats.map((seat,i)=><g key={i} transform={`translate(${seat.x} ${seat.y})`}><circle r="12" fill={i%2?'#b83d4c':'#17644d'}/><circle cy="-2" r="4" fill="#f5d5b7"/><path d="M-7 9Q0 1 7 9" fill="#fff2da"/></g>)}
  <path d="M100 173 Q145 155 190 173L180 194H110Z" fill="#c67d54"/><path d="M113 176h64v13h-64Z" fill="#f1bf73"/>
 </svg>;
}
export function CouchRoom(props: Props) { return <Room {...props}><path d="M76 143Q76 127 91 127H199Q214 127 214 143V167H76Z" fill="#74917a" stroke="#416b55" strokeWidth="4"/><path d="M88 132v24m114-24v24M69 142v23m152-23v23" stroke="#416b55" strokeWidth="7" strokeLinecap="round"/></Room>; }
export function DinnerTable(props: Props) { return <Room {...props}><ellipse cx="145" cy="153" rx="57" ry="24" fill="#c67d54" stroke="#945739" strokeWidth="4"/><circle cx="145" cy="150" r="12" fill="#e0aa5e"/><path d="M145 138v24m-12-12h24" stroke="#fff2da" strokeWidth="3"/></Room>; }
export function FireplaceCircle(props: Props) { return <Room {...props}><path d="M119 143Q113 125 131 116Q126 133 142 137Q143 122 157 112Q153 136 171 143Z" fill="#d95642"/><path d="M129 145Q126 133 140 128Q139 139 150 143Q150 132 160 126Q157 141 166 145Z" fill="#f2b84d"/><path d="M111 154h68" stroke="#85573d" strokeWidth="7" strokeLinecap="round"/></Room>; }

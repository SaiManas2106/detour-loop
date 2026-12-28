"""Verify the frozen NYC MTA equipment alternative sample from a local JSON export."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "51f550146236b0b98682f3de024001701dabfc3cfe67f615fb3761616c90259e"
# All labels were written after reading the complete stored field for that equipment.
# IDs are unique per record, in first-appearance order. The alternative text is never edited.
DEV = {
    'EL283': ('EL282', 'A spaced ID identifies the downtown connection. Street and bus numbers are unrelated.'),
    'EL34X': ('EL618', 'Both starting points direct readers toward the same numbered lift.'),
    'EL446': ('EL478', 'The mezzanine alternative names the exit lift at another station using a hyphen.'),
    'EL609': ('EL612 EL610', 'Street re-entry needs 612. The platform exit sequence also names 610.'),
    'EL610': ('EL609 EL611 EL612', 'The exit sequence uses two lifts. Re-entry adds another.'),
    'EL611': ('EL612 EL609 EL610', 'The re-entry and lower-level path jointly name three distinct lifts.'),
    'EL612': ('EL610 EL609 EL611 EL615', 'The passageway exit counts alongside three lifts on the other route.'),
    'EL613': ('EL611', 'Re-entry after crossing the avenue names one lift.'),
    'EL615': ('EL612', 'The street and passageway instructions both name the same lift.'),
    'EL618': ('EL34X', 'The entrance reference has a suffix. Both approaches point to it.'),
    'EL726X': ('', 'Another lift is suggested without an equipment number.'),
    'EL343': ('', 'The other end of the mezzanine is a location only.'),
    'EL220': ('', 'A replacement warning and alternative rail service do not specify a lift ID.'),
    'EL403': ('', 'Rail transfers only. The numbers are locations.'),
    'EL250': ('', 'The street and bus numbers do not identify the exit lifts.'),
    'EL307': ('', 'Train services and a stair-free transfer are named without equipment IDs.'),
    'EL240': ('', 'The numbers are streets and rail lines.'),
    'EL130': ('', 'The exit lifts are unnamed. The numbered rail and bus services are unrelated.'),
}

TEST = {
    'EL149': ('EL148', 'A specific mezzanine exit precedes the bus connection. Other elevators remain unnamed.'),
    'EL231X': ('EL619', 'Both entry and exit paths refer to the same lift.'),
    'EL317': ('EL773', 'The street entry names a lift. The exit instruction does not identify one.'),
    'EL318': ('EL773', 'Re-entry after contacting an agent specifies an equipment ID.'),
    'EL370': ('EL301', 'One alternative bus connection includes a numbered entrance lift at a different station.'),
    'EL480': ('EL481', 'Only the mezzanine option identifies a specific lift.'),
    'EL481': ('EL480', 'A named exit lift precedes the bus step.'),
    'EL509': ('EL511', 'The mezzanine direction names an access lift before a rail transfer.'),
    'EL510': ('EL511', 'The first lift is explicit. The final transfer is generic.'),
    'EL511': ('EL510', 'The departure step names one lift before rail service changes.'),
    'EL517': ('EL518', 'A lift is named on the mezzanine route for a change of direction.'),
    'EL518': ('EL517', 'The mezzanine route identifies the lift toward the terminal.'),
    'EL619': ('EL231X', 'The unprefixed equipment suffix resolves to EL231X in this station inventory.'),
    'EL752': ('EL753', 'Access from the street uses one specific lift before a direction change.'),
    'EL753': ('EL752', 'The street route specifies a departure lift. Remaining transfers are generic.'),
    'EL771': ('EL772', 'The passageway instruction identifies a platform lift. Bus identifiers are excluded.'),
    'EL773': ('EL317', 'The street instruction points toward a specific entrance lift.'),
    'EL776': ('EL359 EL786 EL785', 'Three location descriptions identify lifts for the alternative stations and directions. These are contextual options.'),
    'EL777': ('EL785 EL359', 'Separate routes identify two lift options to reach the desired direction.'),
    'EL778': ('EL777 EL786 EL785', 'Departure, alternate access and the return direction involve three distinct lifts.'),
    'EL779': ('EL763', 'Two different bus journeys end at the same named entrance lift.'),
    'EL780': ('EL779 EL763', 'The initial exit and later station entrance use different lifts.'),
    'EL781': ('EL780', 'The first platform change specifies a lift. Generic exit elevators are excluded.'),
    'EL785': ('EL786', 'A specific lift serves the direction-change route before transfer.'),
    'EL786': ('EL785', 'One named lift appears in the first alternative to reverse direction.'),
    'EL787': ('EL788', 'The street route specifies one spaced equipment ID before rail travel.'),
    'EL788': ('EL787', 'The street route names a specific lift, followed by ramps.'),
    'EL209': ('', 'The station and bus numbers are unrelated to the unnamed transfer lifts.'),
    'EL487': ('', 'Several bus numbers and street names occur without a specific lift.'),
    'EL123': ('', 'The exit lift is unspecified. The two routes contain street and bus numbers.'),
    'EL731': ('', 'Exit and station access lifts are generic. The numerical references are routes.'),
    'EL721': ('', 'Entrances are identified by location and level only.'),
    'EL238': ('', 'Street numbers and numbered services appear beside generic lift directions.'),
    'EL389': ('', 'The exit and direction change do not name a particular lift.'),
    'EL398': ('', 'The lift at the opposite end of the corridor has no explicit ID.'),
    'EL741': ('', 'A lift is described by where it is in the passageway. No ID is supplied.'),
    'EL206': ('', 'The multiple elevator steps are all unnumbered.'),
    'EL426': ('', 'Transfer and exit lifts are generic. The bus and street numbers are not equipment.'),
    'EL407': ('', 'Time-of-day restrictions and station transfers do not name a lift.'),
    'EL421': ('', 'The paths specify lines and platforms, with no named elevator.'),
    'EL791': ('', 'Underpass and service changes only.'),
    'EL434': ('', 'Rail access and exit steps use unnamed lifts.'),
    'EL183': ('', 'The multiple alternative journeys refer to lifts in general terms.'),
    'EL193': ('', 'A lift is identified by its position, without a number.'),
    'EL197': ('', 'The exit and transfer lifts are not numbered.'),
    'EL763': ('', 'The equipment is unnamed. The number in the linked document address is not a lift.'),
    'EL760': ('', 'The station access lift is not identified. Numerals identify buses and a street.'),
    'EL325': ('', 'Station transfer directions include no equipment identifier.'),
    'EL755': ('', 'Unnumbered lifts serve rail access and exit. Other numbers describe trains and a bus.'),
    'EL323': ('', 'A warning refers to two elevators without equipment numbers.'),
    'EL139': ('', 'The exit elevators are not numbered. Bus numbers and street names are unrelated.'),
}

SEED = 'DL-MTA-20261228|'
DEV_COMPLEXES = {'601', '9', '318', '606'}
# This deliberately broad inventory screen finds records for a separate reading
# of the complete alternative field. It does not decide the expected destinations.
SCREEN = re.compile(r'EL\s*[#-]?\s*\d+|\b\d{2,4}[Xx]\b|(?:elevator|lift)s?\s*(?:No\.?|#)?\s*\d+', re.I)

def load(path):
    if not path.is_file() or path.as_posix().startswith('//'):
        raise ValueError('Specify a local inventory JSON file.')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('Different equipment export. Preserve the frozen study and label a new one separately.')
    source = json.loads(raw)
    elevators = [r for r in source if r['equipmenttype'] == 'EL' and r.get('alternativeroute')]
    records = {r['equipmentno']: r for r in elevators}
    if len(records) != len(elevators) or len(records) != 428:
        raise ValueError('Duplicate IDs or changed record count.')
    return records

def selection(records):
    candidates = {k for k,r in records.items() if SCREEN.search(r['alternativeroute'])}
    used = {str(records[k]['stationcomplexid']) for k in candidates} | {'0', 'None', ''}
    names = {records[k]['station'] for k in candidates}
    controls = []
    for key in sorted(records, key=lambda k: hashlib.sha256((SEED+k).encode()).hexdigest()):
        row = records[key]
        group = str(row['stationcomplexid'])
        if group in used or row['station'] in names or not row['alternativeroute'].strip():
            continue
        controls.append(key)
        used.add(group)
        names.add(row['station'])
        if len(controls) == 32:
            break
    dev = {k for k in candidates if str(records[k]['stationcomplexid']) in DEV_COMPLEXES}
    if (dev | set(controls[:8])) != set(DEV) or ((candidates-dev) | set(controls[8:])) != set(TEST):
        raise ValueError('Selected equipment diverged from the fixed reading.')
    def equipment(labels):
        return set(labels) | {k for targets,_ in labels.values() for k in targets.split()}
    if equipment(DEV) & equipment(TEST):
        raise ValueError('A source or labeled target ID crosses the split.')
    for field in ('station', 'stationcomplexid', 'alternativeroute'):
        if {records[k][field] for k in DEV} & {records[k][field] for k in TEST}:
            raise ValueError('Overlap across development and test sources.')

def project(records, labels):
    cases = []
    for key in sorted(labels):
        row = records[key]
        targets, reason = labels[key]
        if not set(targets.split()) <= records.keys() or key in targets.split():
            raise ValueError('Unexpected label in '+key)
        cases.append(dict(id='NY-'+key, station=row['station'], lift=row['equipmentno'],
                          text=row['alternativeroute'], expected=targets.split(), reason=reason))
    return json.dumps(cases, ensure_ascii=False, indent=2)+'\n'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--out',type=Path,help='Create new files in a local directory, never overwrite existing files')
    args=parser.parse_args()
    records=load(args.inventory)
    selection(records)
    for name, labels in [('external-dev',DEV), ('external-test',TEST)]:
        result=project(records,labels)
        if args.out:
            args.out.mkdir(exist_ok=True,parents=True)
            with (args.out/(name+'.json')).open('x',encoding='utf-8',newline='\n') as stream:
                stream.write(result)
        elif result!=(ROOT/'data'/(name+'.json')).read_text(encoding='utf-8'):
            raise SystemExit('Frozen projection changed. Preserve the original and inspect the source.')
        print(name,len(labels),'records',sum(len(t.split()) for t,_ in labels.values()),
              'links',hashlib.sha256(result.encode()).hexdigest())

if __name__=='__main__':
    main()

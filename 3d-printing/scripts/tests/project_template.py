"""A minimal saved Bambu project for tests that write a project (not a test itself)."""
import json
import zipfile

CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PROD = 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'


def template(path):
    """A minimal saved Bambu project: one object, one plate, a 330 x 320 bed."""
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{CORE}" xmlns:p="{PROD}">'
             '<metadata name="Title">t</metadata><resources><object id="2" type="model"><components>'
             '<component p:path="/3D/Objects/object_1.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
             '</components></object></resources><build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 100 100 0"/></build></model>')
    sub = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{CORE}"><resources><object id="1" type="model">'
           '<mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/><vertex x="0" y="0" z="1"/>'
           '</vertices><triangles><triangle v1="0" v2="2" v3="1"/><triangle v1="0" v2="1" v3="3"/><triangle v1="1" v2="2" v3="3"/>'
           '<triangle v1="0" v2="3" v3="2"/></triangles></mesh></object></resources></model>')
    cfg = ('<?xml version="1.0" encoding="UTF-8"?><config><object id="2"><metadata key="name" value="t"/>'
           '<part id="1" subtype="normal_part"><metadata key="name" value="p"/></part></object>'
           '<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Haunted House - continuous glow moon"/>'
           '<metadata key="locked" value="false"/><metadata key="filament_maps" value="1 1 1 2 2"/>'
           '<model_instance><metadata key="object_id" value="2"/><metadata key="instance_id" value="0"/></model_instance></plate></config>')
    settings = {'printable_area': ['0x0', '330x0', '330x320', '0x320'], 'wipe_tower_x': ['165'], 'wipe_tower_y': ['250'],
                'filament_colour': ['#FFFFFF'] * 5, 'filament_type': ['PLA'] * 5,
                'nozzle_temperature': [str(220 + f) for f in range(5) for _ in range(3)],     # per filament x 3 nozzle variants
                'flush_volumes_matrix': [str(100 * e + 10 * i + j) for e in range(2) for i in range(5) for j in range(5)],   # per nozzle
                'different_settings_to_system': ['process'] + [f'f{f}' for f in range(5)] + ['printer'],   # process, per filament, printer
                'nozzle_diameter': ['0.4', '0.4']}
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('3D/3dmodel.model', model); z.writestr('3D/Objects/object_1.model', sub)
        z.writestr('Metadata/model_settings.config', cfg); z.writestr('Metadata/project_settings.config', json.dumps(settings))
        z.writestr('3D/_rels/3dmodel.model.rels', '<Relationships/>')

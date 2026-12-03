import sys
sys.path.insert(0, '.')
from core.importer import build_model
from core.model import Model

model = build_model()
print('Nodes:', model.num_nodes)
print('Members:', model.num_members)
print('Supports:', model.num_supports)
print('Sections:', len(model.sections))
print('Materials:', len(model.materials))
print('Sample node:', model.nodes[0].node_id, model.nodes[0].x, model.nodes[0].y, model.nodes[0].z)
print('Sample member:', model.members[0].member_id, model.members[0].start_node, model.members[0].end_node, model.members[0].group)
print('Sample support:', model.supports[0].node_id, model.supports[0].restraint)

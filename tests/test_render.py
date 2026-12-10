import pytest
from conftest import references, resolved_doctree, signatures, warnings
from sphinx import addnodes

SOURCE = '''
.. go:package:: shapes

.. go:type:: Polygon struct

   .. go:field:: Vertices []Point

   .. go:method:: Contains(p Point) bool

      :param p: The point.
      :type p: Point

   References from the type: :go:meth:`Contains`, :go:field:`Vertices`.

.. go:type:: Point struct

.. go:func:: NewPolygon(vertices ...Point) (*Polygon, error)

.. go:const:: MaxSides = 100

.. go:var:: Origin Point

.. go:const:: Pi

.. go:field:: Loose int

References: :go:type:`Polygon`, :go:meth:`Polygon.Contains`, :go:func:`~shapes.NewPolygon`,
:go:const:`MaxSides`, :go:var:`the origin <Origin>`, :go:field:`Polygon.Vertices`, :go:pkg:`shapes`,
:go:field:`Loose`.
'''


@pytest.fixture
def app(build):
    return build(SOURCE)


def test_no_warnings(app):
    assert warnings(app) == []


@pytest.mark.parametrize('node_id, text', [
    ('go-shapes.Polygon', 'type Polygon struct'),
    ('go-shapes.Polygon.Vertices', 'Polygon.Vertices []Point'),
    ('go-shapes.Polygon.Contains', 'func Polygon.Contains(p Point) bool'),
    ('go-shapes.NewPolygon', 'func NewPolygon(vertices ...Point) (*Polygon, error)'),
    ('go-shapes.Point', 'type Point struct'),
    ('go-shapes.MaxSides', 'const MaxSides = 100'),
    ('go-shapes.Origin', 'var Origin Point'),
    ('go-shapes.Pi', 'const Pi'),
    ('go-shapes.Loose', 'Loose int'),
])
def test_signature(app, node_id, text):
    assert signatures(app)[node_id] == text


@pytest.mark.parametrize('directive, sig, node_id, text', [
    ('type', 'Pair[T any] struct', 'go-Pair', 'type Pair[T any] struct'),
    ('func', 'Max[T cmp.Ordered](a, b T) T', 'go-Max', 'func Max[T cmp.Ordered](a, b T) T'),
    ('func', 'Run()', 'go-Run', 'func Run()'),
    ('var', 'Origin   Point  ', 'go-Origin', 'var Origin Point'),
])
def test_signature_spacing(build, directive, sig, node_id, text):
    app = build(f'.. go:{directive}:: {sig}\n')
    assert signatures(app)[node_id] == text


def test_references(app):
    assert references(app) == {
        'Point': 'go-shapes.Point',
        'Contains': 'go-shapes.Polygon.Contains',
        'Vertices': 'go-shapes.Polygon.Vertices',
        'Polygon': 'go-shapes.Polygon',
        'Polygon.Contains': 'go-shapes.Polygon.Contains',
        'NewPolygon': 'go-shapes.NewPolygon',
        'MaxSides': 'go-shapes.MaxSides',
        'the origin': 'go-shapes.Origin',
        'Polygon.Vertices': 'go-shapes.Polygon.Vertices',
        'shapes': 'go-package-shapes',
        'Loose': 'go-shapes.Loose',
    }


def test_index_entries(app):
    entries = [entry[1] for node in resolved_doctree(app).findall(addnodes.index) for entry in node['entries']]
    assert entries == ['shapes.Polygon', 'shapes.Polygon.Vertices', 'shapes.Polygon.Contains', 'shapes.Point',
                       'shapes.NewPolygon', 'shapes.MaxSides', 'shapes.Origin', 'shapes.Pi',
                       'shapes.Loose']


def test_no_index_entry(build):
    app = build('.. go:func:: Run()\n   :no-index-entry:\n\n:go:func:`Run`\n')
    assert [node['entries'] for node in resolved_doctree(app).findall(addnodes.index)] == [[]]
    assert references(app) == {'Run': 'go-Run'}


def test_no_package(build):
    app = build('.. go:type:: Box struct\n\n   .. go:method:: Open()\n\n:go:meth:`Box.Open`\n')
    assert warnings(app) == []
    assert references(app) == {'Box.Open': 'go-Box.Open'}


def test_reference_by_full_name_from_other_package(build):
    app = build('.. go:package:: a\n\n.. go:type:: Box struct\n\n.. go:package:: b\n\n:go:type:`a.Box`\n')
    assert warnings(app) == []
    assert references(app) == {'a.Box': 'go-a.Box'}


def test_package_on_other_page(build):
    app = build(':go:type:`shapes.Polygon` :go:pkg:`shapes`', pages={
        'other': ':orphan:\n\n.. go:package:: shapes\n\n.. go:type:: Polygon struct\n',
    })
    assert warnings(app) == []
    assert references(app) == {'shapes.Polygon': 'other.html#go-shapes.Polygon',
                               'shapes': 'other.html#go-package-shapes'}


def test_package_no_index(build):
    app = build('.. go:package:: shapes\n   :no-index:\n\n.. go:type:: Polygon struct\n\n'
                ':go:pkg:`shapes` :go:type:`Polygon`\n')
    assert warnings(app) == [f'{app.srcdir / "index.rst"}:6: WARNING: go:pkg reference target not found: shapes']
    assert references(app) == {'Polygon': 'go-shapes.Polygon'}


def test_missing_reference(build):
    app = build(':go:type:`Missing`')
    assert warnings(app) == [f'{app.srcdir / "index.rst"}:1: WARNING: go:type reference target not found: Missing']
    assert references(app) == {}


def test_any_reference(build):
    app = build('.. go:package:: shapes\n\n.. go:type:: Polygon struct\n\n'
                '.. _label:\n\nLabel\n-----\n\n:any:`Polygon` :any:`label`\n')
    assert warnings(app) == []
    assert references(app) == {'Polygon': 'go-shapes.Polygon', 'Label': 'label'}


def test_no_name(build):
    app = build('.. go:type:: (r *T) struct\n\n   .. go:field:: X int\n')
    assert warnings(app) == []
    assert signatures(app) == {'go-X': 'X int'}
    assert app.env.get_domain('go').objects == {'X': ('index', 'field', 'go-X')}


def test_duplicate(build):
    app = build('.. go:func:: Run()\n\n.. go:func:: Run()\n')
    assert warnings(app) == []
    assert [node['ids'] for node in resolved_doctree(app).findall(addnodes.desc_signature)] == [['go-Run'], []]


def test_rebuild_removes_objects(build, tmp_path):
    app = build('.. go:func:: Run()\n', pages={'other': ':orphan:\n\n.. go:func:: Stop()\n'})
    (tmp_path / 'index.rst').write_text('.. go:func:: Start()\n')
    app.build()
    assert app.env.get_domain('go').objects == {'Start': ('index', 'func', 'go-Start'),
                                                'Stop': ('other', 'func', 'go-Stop')}


def test_parallel_build(build):
    pages = {f'page{i}': f':orphan:\n\n.. go:package:: shapes\n   :no-index:\n\n.. go:type:: T{i} struct\n'
             for i in range(8)}
    app = build(':go:type:`shapes.T0` :go:type:`shapes.T3`', pages=pages, parallel=2)
    assert warnings(app) == []
    assert references(app) == {'shapes.T0': 'page0.html#go-shapes.T0', 'shapes.T3': 'page3.html#go-shapes.T3'}


def test_objects_inventory(app):
    assert ('shapes.Polygon.Contains', 'shapes.Polygon.Contains', 'method', 'index', 'go-shapes.Polygon.Contains',
            1) in list(app.env.get_domain('go').get_objects())

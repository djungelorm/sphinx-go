#
# Copyright 2026 djungelorm
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

""" The go domain: directives for the objects of a Go package, and roles that refer to them

A package directive sets the package of the objects after it. A type, function, constant or variable
is named within the package, and a method or field within the type whose directive holds it. A role
refers to an object by its name within the current type or package, or by its full name, such as
``shapes.Polygon.Area``.
"""

import re
from collections.abc import Iterator, Set
from typing import Any, ClassVar, cast

from docutils import nodes
from docutils.nodes import Element, Node
from docutils.parsers.rst import directives
from sphinx import addnodes
from sphinx.addnodes import desc_signature, pending_xref
from sphinx.builders import Builder
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, ObjType
from sphinx.environment import BuildEnvironment
from sphinx.locale import _
from sphinx.roles import XRefRole
from sphinx.util.docfields import Field, TypedField
from sphinx.util.docutils import SphinxDirective
from sphinx.util.nodes import make_refnode
from sphinx.util.typing import OptionSpec

# The name at the start of a signature
_NAME = re.compile(r'\s*([A-Za-z_]\w*)(.*)', re.DOTALL)


class GoObject(ObjectDescription[str]):
    """ An object of a package, documented with its signature: the name, then the rest as Go declares it """

    doc_field_types = [
        TypedField('parameter', label=_('Parameters'), names=('param', 'parameter'),
                   typerolename='type', typenames=('type',), can_collapse=True),
        Field('returnvalue', label=_('Returns'), has_arg=False, names=('returns', 'return')),
        Field('returntype', label=_('Return type'), has_arg=False, names=('rtype',)),
    ]

    # The prefix shown before the name, such as func
    keyword = ''
    # Whether the object is named within the type that holds it
    member = False

    def handle_signature(self, sig: str, signode: desc_signature) -> str:
        match = _NAME.match(sig)
        if match is None:
            raise ValueError(f'No name in the Go signature {sig!r}')
        name, rest = match.groups()
        if self.keyword:
            signode += addnodes.desc_annotation(self.keyword + ' ', self.keyword + ' ')
        owner = self.env.ref_context.get('go:type') if self.member else None
        if owner:
            signode += addnodes.desc_addname(owner + '.', owner + '.')
        signode += addnodes.desc_name(name, name)
        # Parameters and type parameters follow the name directly, as in Contains(p Point)
        rest = rest.rstrip()
        if rest[:1].isspace():
            signode += addnodes.desc_sig_space()
            rest = rest.lstrip()
        if rest:
            signode += nodes.Text(rest)
        package = self.env.ref_context.get('go:package')
        return '.'.join(part for part in (package, owner, name) if part)

    def add_target_and_index(self, name: str, sig: str, signode: desc_signature) -> None:
        target = 'go-' + name
        if target not in self.state.document.ids:
            signode['names'].append(target)
            signode['ids'].append(target)
            self.state.document.note_explicit_target(signode)
            cast('GoDomain', self.env.get_domain('go')).note_object(name, self.objtype, target)
        if 'no-index-entry' not in self.options:
            self.indexnode['entries'].append(('single', name, target, '', None))


class GoType(GoObject):
    keyword = 'type'

    def before_content(self) -> None:
        # The members a type's directive holds are named within it
        if self.names:
            self.env.ref_context['go:type'] = self.names[-1].rsplit('.', 1)[-1]

    def after_content(self) -> None:
        self.env.ref_context.pop('go:type', None)


class GoFunction(GoObject):
    keyword = 'func'


class GoMethod(GoObject):
    keyword = 'func'
    member = True


class GoConstant(GoObject):
    keyword = 'const'


class GoVariable(GoObject):
    keyword = 'var'


class GoField(GoObject):
    member = True


class GoPackage(SphinxDirective):
    """ Sets the package of the objects that follow """

    has_content = False
    required_arguments = 1
    option_spec: ClassVar[OptionSpec] = {'no-index': directives.flag}

    def run(self) -> list[Node]:
        name = self.arguments[0].strip()
        self.env.ref_context['go:package'] = name
        if 'no-index' in self.options:
            return []
        target = 'go-package-' + name
        node = nodes.target('', '', ids=[target], ismod=True)
        self.state.document.note_explicit_target(node)
        cast('GoDomain', self.env.get_domain('go')).note_object(name, 'package', target)
        return [node]


class GoXRefRole(XRefRole):
    def process_link(self, env: BuildEnvironment, refnode: Element, has_explicit_title: bool,
                     title: str, target: str) -> tuple[str, str]:
        refnode['go:package'] = env.ref_context.get('go:package')
        refnode['go:type'] = env.ref_context.get('go:type')
        # A leading ~ shows only the last part of the name
        if not has_explicit_title and title.startswith('~'):
            title = title[1:].rsplit('.', 1)[-1]
        return title, target.lstrip('~')


class GoDomain(Domain):
    name = 'go'
    label = 'Go'
    object_types = {
        'package': ObjType(_('package'), 'pkg'),
        'type': ObjType(_('type'), 'type'),
        'func': ObjType(_('function'), 'func'),
        'method': ObjType(_('method'), 'meth'),
        'const': ObjType(_('constant'), 'const'),
        'var': ObjType(_('variable'), 'var'),
        'field': ObjType(_('field'), 'field'),
    }
    directives = {
        'package': GoPackage,
        'type': GoType,
        'func': GoFunction,
        'method': GoMethod,
        'const': GoConstant,
        'var': GoVariable,
        'field': GoField,
    }
    roles = {objtype.roles[0]: GoXRefRole() for objtype in object_types.values()}
    initial_data: ClassVar[dict[str, Any]] = {'objects': {}}

    @property
    def objects(self) -> dict[str, tuple[str, str, str]]:
        """ Map the full name of each object to its page, object type and node id """
        return cast(dict[str, tuple[str, str, str]], self.data['objects'])

    def note_object(self, name: str, objtype: str, target: str) -> None:
        self.objects[name] = (self.env.docname, objtype, target)

    def clear_doc(self, docname: str) -> None:
        for name, (doc, _objtype, _target) in list(self.objects.items()):
            if doc == docname:
                del self.objects[name]

    def merge_domaindata(self, docnames: Set[str], otherdata: dict[str, Any]) -> None:
        for name, entry in otherdata['objects'].items():
            if entry[0] in docnames:
                self.objects[name] = entry

    def _find(self, node: pending_xref, target: str) -> str | None:
        """ The full name of the object a reference names: in the current type, in the current package, or in full """
        package = node.get('go:package')
        owner = node.get('go:type')
        candidates = []
        if package and owner:
            candidates.append(f'{package}.{owner}.{target}')
        if package:
            candidates.append(f'{package}.{target}')
        candidates.append(target)
        return next((name for name in candidates if name in self.objects), None)

    def resolve_xref(self, env: BuildEnvironment, fromdocname: str, builder: Builder, typ: str, target: str,
                     node: pending_xref, contnode: Element) -> nodes.reference | None:
        name = self._find(node, target)
        if name is None:
            return None
        docname, _objtype, anchor = self.objects[name]
        return make_refnode(builder, fromdocname, docname, anchor, contnode, name)

    def resolve_any_xref(self, env: BuildEnvironment, fromdocname: str, builder: Builder, target: str,
                         node: pending_xref, contnode: Element) -> list[tuple[str, nodes.reference]]:
        name = self._find(node, target)
        if name is None:
            return []
        docname, objtype, anchor = self.objects[name]
        role = f'go:{self.role_for_objtype(objtype)}'
        return [(role, make_refnode(builder, fromdocname, docname, anchor, contnode, name))]

    def get_objects(self) -> Iterator[tuple[str, str, str, str, str, int]]:
        for name, (docname, objtype, anchor) in self.objects.items():
            yield name, name, objtype, docname, anchor, 1

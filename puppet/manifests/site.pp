node 'phoenixops-control.phoenixops.internal' {
  include phoenixops_monitoring::collect
}

node 'phoenixops-web-1.phoenixops.internal' {
  include phoenixops_web
}

node 'phoenixops-web-2.phoenixops.internal' {
  include phoenixops_web
}

node default {
}

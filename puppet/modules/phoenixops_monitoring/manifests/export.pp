class phoenixops_monitoring::export {

  $host_name = $facts['networking']['hostname']
  $address   = $facts['networking']['ip']

  @@file { "/etc/nagios4/conf.d/phoenixops/discovered/${host_name}.cfg":
    ensure  => file,
    owner   => 'root',
    group   => 'nagios',
    mode    => '0644',
    content => epp('phoenixops_monitoring/web.cfg.epp', {
      'host_name' => $host_name,
      'address'   => $address,
    }),
    tag     => 'phoenixops_nagios_discovery',
  }

}

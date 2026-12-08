class phoenixops_monitoring::collect {

  file { '/etc/nagios4/conf.d/phoenixops/discovered':
    ensure => directory,
    owner  => 'root',
    group  => 'nagios',
    mode   => '0755',
  }

  File <<| tag == 'phoenixops_nagios_discovery' |>>

}
